from base64 import b64encode
from hashlib import sha256, sha512
from io import StringIO
import json
import os
from random import random
from sys import argv
from flask import Flask
from flask_cors import CORS
from flask_restful import Api, Resource
from flask_mail import Mail, Message
from celery import Celery, shared_task
from celery.schedules import crontab
import pandas as pd
from sqlalchemy import func
from datetime import datetime, timedelta, timezone
from flask import Response, request, make_response, send_file, stream_with_context
from orm import *

from sqlalchemy import event
from sqlalchemy.engine import Engine

@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

app = Flask(__name__)
CORS(app)

database_url = os.getenv("DATABASE_URL", "sqlite:///database.sqlite3")
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db_schema = os.getenv("DB_SCHEMA", "").strip()
if database_url.startswith("postgresql") and db_schema:
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "connect_args": {
            "options": f"-csearch_path={db_schema},public"
        }
    }

api = Api(app)
db.init_app(app)
app.app_context().push()

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', '')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', app.config['MAIL_USERNAME'])

mail = Mail(app)

app.config['broker_url'] = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
app.config['result_backend'] = os.getenv('CELERY_RESULT_BACKEND', os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0'))
app.config['enable_utc'] = True
app.config['timezone'] = os.getenv('CELERY_TIMEZONE', 'Asia/Kolkata')

celery = Celery(app.name, broker=app.config['broker_url'])
celery.conf.update(app.config)

celery.conf.beat_schedule = {
    'send-daily-email-6pm': {
        'task': 'send_daily_email',
        'schedule': crontab(hour=12, minute=30),  # 6 PM IST (UTC + 5:30)
    },
    'send-monthly-email-first-day': {
        'task': 'send_monthly_report',
        'schedule': crontab(hour=0, minute=0, day_of_month=1),  # 1st day of every month at midnight
    },
}
celery.conf.timezone = 'Asia/Kolkata'

@celery.task(name='send_daily_email', bind=True, max_retries=5, default_retry_delay=60)
def send_daily_email(self):
    influencers = AdRequest.query\
        .with_entities(
            AdRequest.influencer_id,
            func.count(AdRequest.request_id).label('request_count')
        )\
        .filter(AdRequest.sponsor_updated == 1)\
        .group_by(AdRequest.influencer_id)\
        .all()

    for influencer_id, count in influencers:
        try:
            influencer = Influencer.query.get(influencer_id)
            msg = Message(
                subject="Daily Reminder",
                recipients=[influencer.email],
                body=f"Dear {influencer.name},\n\n" +\
                     f"You have {count} pending ad requests that need your attention.\n\n" +\
                     "Regards,\n" +\
                     "Influencia"
            )
            with app.app_context():
                mail.send(msg)
        except Exception as exc:
            print(f"Failed to send email to {influencer.email}: {str(exc)}")
            raise self.retry(exc=exc)

def generate_monthly_report(sponsor_id, report_year, report_month):
    sponsor = Sponsor.query.get(sponsor_id)
    campaigns = Campaign.query.filter_by(
        sponsor_id=sponsor_id,
        created_year=report_year,
        created_month=report_month
    ).all()
    total_campaigns = len(campaigns)
    total_ads_requests = 0
    total_budget_used = 0

    campaign_rows = ""
    for campaign in campaigns:
        ads_done = AdRequest.query.filter(AdRequest.campaign_id == campaign.campaign_id).count()
        total_ads_requests += ads_done
        total_budget_used += campaign.spent

        campaign_rows += f"""
        <tr>
            <td>{campaign.name}</td>
            <td>{campaign.description}</td>
            <td>{ads_done}</td>
            <td>{campaign.budget}</td>
            <td>{campaign.spent}</td>
        </tr>
        """

    budget_remaining = sponsor.budget - sponsor.spent

    html_content = f"""
        <html>
        <head>
            <title>Monthly Sponsor Report - {report_month}/{report_year}</title>
        </head>
        <body>
            <h1>Monthly Sponsor Report</h1>
            <h2>Date: {report_month}/{report_year}</h2>
            <h2>Sponsor: {sponsor.name}</h2>
            <p>Total Campaigns: {total_campaigns}</p>
            <p>Total Ads Requests Done: {total_ads_requests}</p>
            <p>Budget Used: {total_budget_used}</p>
            <p>Budget Remaining: {budget_remaining}</p>
            <table>
                <tr>
                    <th>Campaign Name</th>
                    <th>Description</th>
                    <th>Ads Completed</th>
                    <th>Campaign Budget</th>
                    <th>Budget Used</th>
                </tr>
                {campaign_rows}
            </table>
        </body>
        </html>
        """

    return html_content

@celery.task(name='send_monthly_report',bind=True, max_retries=5, default_retry_delay=60)
def send_monthly_report(self):
    today = datetime.now(timezone.utc)
    first_day_of_current_month = today.replace(day=1)
    last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
    report_year = last_day_of_previous_month.year
    report_month = last_day_of_previous_month.month

    sponsors = Sponsor.query.all()
    
    for sponsor in sponsors:
        try:
            msg = Message(
                subject=f"Monthly Report - {report_month}/{report_year}",
                recipients=[sponsor.email],
                html=generate_monthly_report(sponsor.sponsor_id, report_year, report_month)
            )
            with app.app_context():
                mail.send(msg)
        except Exception as exc:
            print(f"Failed to send report to {sponsor.email}: {str(exc)}")
            raise self.retry(exc=exc)

@celery.task(bind=True, max_retries=5, default_retry_delay=60)
def send_campaign_sheet(self, sponsor_id, sponsor_email):
    campaigns = Campaign.query.filter_by(sponsor_id=sponsor_id).all()
    df = pd.DataFrame([r.__dict__ for r in campaigns])
    df = df.drop(columns=['_sa_instance_state', 'sponsor_id'], errors='ignore')

    csv_buffer = StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)

    try:
        msg = Message(
            subject="Campaign Sheet",
            recipients=[sponsor_email],
            body="Dear Sponsor,\n\n" +\
                 "Please find the attached campaign sheet.\n\n" +\
                 "Regards,\n" +\
                 "Influencia"
        )
        msg.attach("campaign_sheet.csv", "text/csv", csv_buffer.getvalue())
        with app.app_context():
            mail.send(msg)
    except Exception as exc:
        print(f"Error sending campaign sheet to {sponsor_email}: {str(exc)}")
        raise self.retry(exc=exc)


# class HomePage(Resource):
    
#     def get(self):

#         return send_file("../frontend2/templates/index.html")
    
class LoginPage(Resource):
    
    # def get(self):

    #     return send_file("../frontend2/templates/login.html")
    
    
    def post(self):

        try: username = request.json["username"]
        except: return make_response({"error_code" : "LOGIN001", "error_message" : "Usename is required"}, 400)
        try : password = request.json["password"]
        except: return make_response({"error_code" : "LOGIN002", "error_message" : "Password is required"}, 400)

        username_digest = sha256(username.encode("utf-16")).hexdigest()
        len_password = len(password)
        final_digest = sha512((username_digest[20:41] + password[:len_password] + username_digest[41:] + password[len_password:] + username_digest[:20]).encode("utf-16")).hexdigest()

        user = Login.query.filter_by(username=username).first()
        if user is None: return make_response({"error_code" : "LOGIN003", "error_message" : "User doesn't exist"}, 401)

        if(user.hash != final_digest): return make_response({"error_code" : "LOGIN004", "error_message" : "Invalid credentials"}, 401)

        session_id = sha256((username + str(random())).encode("utf-16")).hexdigest()
        session = Session(session_id=session_id, username=username)
        
        db.session.add(session)
        db.session.commit()

        return {"session_id" : session_id, "role" : user.role}

class CreateAccountPage(Resource):  
    
    # def get(self):

    #     return send_file("../frontend2/templates/create_account.html")
    
    def post(self):

        try: username = request.form["username"]
        except: return make_response({"error_code" : "CREATE001", "error_message" : "Usename is required"}, 400)
        try : password = request.form["password"]
        except: return make_response({"error_code" : "CREATE002", "error_message" : "Password is required"}, 400)

        user = Login.query.filter_by(username=username).first()
        if user is not None: return make_response({"error_code" : "CREATE003", "error_message" : "Username already exists"}, 400)

        username_digest = sha256(username.encode("utf-16")).hexdigest()
        len_password = len(password)
        final_digest = sha512((username_digest[20:41] + password[:len_password] + username_digest[41:] + password[len_password:] + username_digest[:20]).encode("utf-16")).hexdigest()

        try: role = request.form["role"]
        except: return make_response({"error_code" : "CREATE004", "error_message" : "Role is required"}, 400)

        if(role == "sponsor"):

            try: name = request.form["name"]
            except: return make_response({"error_code" : "SPONSOR-CREATE001", "error_message" : "Name is required"}, 401)
            try: industry_id = request.form["industry"]
            except: return make_response({"error_code" : "SPONSOR-CREATE002", "error_message" : "Industry is required"}, 401)
            try: budget = request.form["budget"]
            except: return make_response({"error_code" : "SPONSOR-CREATE003", "error_message" : "Budget is required"}, 401)
            try: contact = request.form["contact"]
            except: return make_response({"error_code" : "SPONSOR-CREATE004", "error_message" : "Contact is required"}, 401)
            try: image = request.files["image"].read()
            except: return make_response({"error_code" : "SPONSOR-CREATE005", "error_message" : "Image is required"}, 401)
            try: email = request.form['email']
            except: return make_response({"error_code" : "SPONSOR-CREATE006", "error_message" : "Email is required"}, 401)

            if Industry.query.filter_by(industry_id=industry_id).first() is None: return make_response({"error_code" : "SPONSOR-CREATE007", "error_message" : "Industry does not exist"}, 401)

            sponsor = Sponsor(name=name, industry_id=industry_id, budget=budget, contact=contact, profile_pic=image, email=email)
            db.session.add(sponsor)
            db.session.commit()

            user = Login(username=username, hash=final_digest, id = sponsor.sponsor_id, role=role)
            db.session.add(user)
            db.session.commit()

        else:

            try: name = request.form["name"]
            except: return make_response({"error_code" : "INFLUENCER-CREATE001", "error_message" : "Name is required"}, 401)
            try: image = request.files["image"].read()
            except: return make_response({"error_code" : "INFLUENCER-CREATE002", "error_message" : "Image is required"}, 401)
            try: followers_count = int(request.form["followers_count"])
            except: return make_response({"error_code" : "INFLUENCER-CREATE003", "error_message" : "Followers count is required"}, 401)
            try: upi_id = request.form["upi_id"]
            except: return make_response({"error_code" : "INFLUENCER-CREATE004", "error_message" : "UPI ID is required"}, 401)
            try: industry_id = request.form["industry"]
            except: return make_response({"error_code" : "INFLUENCER-CREATE005", "error_message" : "Industry is required"}, 401)
            try: instagram_id = request.form["instagram_id"]
            except: return make_response({"error_code" : "INFLUENCER-CREATE006", "error_message" : "Instagram ID is required"}, 401)
            try: contact = request.form["contact"]
            except: return make_response({"error_code" : "INFLUENCER-CREATE007", "error_message" : "Contact is required"}, 401)
            try: email = request.form['email']
            except: return make_response({"error_code" : "INFLUENCER-CREATE008", "error_message" : "Email is required"}, 401)

            if Industry.query.filter_by(industry_id=industry_id).first() is None: return make_response({"error_code" : "INFLUENCER-CREATE009", "error_message" : "Industry does not exist"}, 401)

            if(followers_count < 1000) : reach = "low"
            elif(followers_count < 10000) : reach = "medium"
            else : reach = "high"

            influencer = Influencer(name=name, profile_pic=image, followers_count=followers_count, upi_id=upi_id, reach=reach, industry_id=industry_id, instagram_id=instagram_id, contact=contact, email=email)
            db.session.add(influencer)
            db.session.commit()

            user = Login(username=username, hash=final_digest, id=influencer.influencer_id, role=role)
            db.session.add(user)
            db.session.commit()

        session_id = sha256((username + str(random())).encode("utf-16")).hexdigest()
        session = Session(session_id=session_id, username=username)
        
        db.session.add(session)
        db.session.commit()

        return {"session_id" : session_id, "role" : role}

class Industries(Resource):

    def get(self):

        industries = Industry.query.all()
        return {"industries" : [{"id" : x.industry_id, "name" : x.name} for x in industries]}

# class AdminHome(Resource):

#     def get(self):

#         return send_file("../frontend2/templates/admin.html")

class AdminHomePage(Resource):
    
    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        admin = Admin.query.filter_by(admin_id=user.id).first()
        active_campaigns = []
        
        flagged_campaigns = []
        flagged_influencers = []
        flagged_sponsors = []

        for x in Campaign.query.all(): 
            if x.assigned_to is not None: 
                if (x.is_flagged == 0): 
                    if (x.completion_percent < 100):
                        active_campaigns.append({"id" : x.campaign_id, "name" : x.name, "completion_percent" : x.completion_percent})
                else : 
                    flagged_campaigns.append({"id" : x.campaign_id, "name" : x.name})

        for x in Influencer.query.all():
            if x.is_flagged == 1: flagged_influencers.append({"id" : x.influencer_id, "name" : x.name})

        for x in Sponsor.query.all():
            if x.is_flagged == 1: flagged_sponsors.append({"id" : x.sponsor_id, "name" : x.name})

        return {"name" : admin.name, "ongoing_campaigns" : active_campaigns, "flagged_campaigns" : flagged_campaigns, "flagged_influencers" : flagged_influencers, "flagged_sponsors" : flagged_sponsors}
    
class AdminCampaignViewPage(Resource):

    def get(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()
        if campaign is None: return make_response({"error_code" : "CAMPAIGN001", "error_message" : "Campaign does not exist"}, 401)

        return {"campaign_id" : campaign_id, "sponsor_id" : campaign.sponsor_id, "name" : campaign.name, "budget": campaign.budget, "sponsor_name" : campaign.sponsor.name, "description" : campaign.description, "start_date" : campaign.start_date, "end_date" : campaign.end_date, "goal" : campaign.goal, "visibility" : campaign.visibility, "assigned_to" : campaign.influencer.name, "payment_status" : campaign.payment_status, "is_flagged" : campaign.is_flagged, "completion_percent" : campaign.completion_percent, "contact" : campaign.contact}

class AdminInfluencerViewPage(Resource):

    def get(self, influencer_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=influencer_id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER001", "error_message" : "Influencer does not exist"}, 401)

        def generate():
            data = {
                "influencer_id": influencer_id,
                "name": influencer.name,
                "industry": influencer.industry,
                "followers_count": influencer.followers_count,
                "profile_pic": b64encode(influencer.profile_pic).decode(),
                "instagram_id": influencer.instagram_id,
                "contact": influencer.contact,
                "ads_completed": influencer.ads_completed
            }
            yield json.dumps(data)

        return Response(
            stream_with_context(generate()),
            mimetype='application/json',
            headers={
                'Connection': 'keep-alive',
                'Transfer-Encoding': 'chunked',
                'Cache-Control': 'no-cache'
            }
        )
    
class AdminSponsorViewPage(Resource):

    def get(self, sponsor_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=sponsor_id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR001", "error_message" : "Sponsor does not exist"}, 401)

        def generate():
            data = {
                "sponsor_id" : sponsor_id, 
                "name" : sponsor.name, 
                "budget" : sponsor.budget, 
                "contact" : sponsor.contact, 
                "profile_pic" : b64encode(sponsor.profile_pic).decode(), 
                "industry" : sponsor.industry.name, 
                "spent" : sponsor.spent
            }
            yield json.dumps(data)

        return Response(
            stream_with_context(generate()),
            mimetype='application/json',
            headers={
                'Connection': 'keep-alive',
                'Transfer-Encoding': 'chunked',
                'Cache-Control': 'no-cache'
            }
        )

class AdminFlag(Resource):

    def post(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        try: entity = request.json["entity"]
        except: return make_response({"error_code" : "ADMIN004", "error_message" : "Entity is required"}, 401)

        try: entity_id = request.json["entity_id"]
        except: return make_response({"error_code" : "ADMIN005", "error_message" : "Entity ID is required"}, 401)

        try: flag = int(request.json["flag"])
        except: return make_response({"error_code" : "ADMIN006", "error_message" : "Flag is required"}, 401)

        if entity == "campaign":

            campaign = Campaign.query.filter_by(campaign_id=entity_id).first()
            if campaign is None: return make_response({"error_code" : "ADMIN006", "error_message" : "Campaign does not exist"}, 401)

            if(campaign.completion_percent == 100): return make_response({"error_code" : "ADMIN010", "error_message" : "Campaign is already completed"}, 401)

            campaign.is_flagged = flag

        elif entity == "influencer":

            influencer = Influencer.query.filter_by(influencer_id=entity_id).first()
            if influencer is None: return make_response({"error_code" : "ADMIN007", "error_message" : "Influencer does not exist"}, 401)

            influencer.is_flagged = flag

        elif entity == "sponsor":

            sponsor = Sponsor.query.filter_by(sponsor_id=entity_id).first()
            if sponsor is None: return make_response({"error_code" : "ADMIN008", "error_message" : "Sponsor does not exist"}, 401)

            sponsor.is_flagged = flag

        else: return make_response({"error_code" : "ADMIN009", "error_message" : "Invalid entity"}, 401)

        db.session.commit()

        return make_response({"message" : "Success"}, 200)

class AdminFindPage(Resource):
    
    def get(self, search):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        campaigns = []
        influencer = []
        sponsors = []

        for x in Campaign.query.filter(Campaign.name.like("%" + search + "%")).all(): 
            if(not x.is_flagged): campaigns.append({"id" : x.campaign_id, "name" : x.name, })
        for x in Influencer.query.filter(Influencer.name.like("%" + search + "%")).all():
            if(not x.is_flagged): influencer.append({"id" : x.influencer_id, "name" : x.name})
        for x in Sponsor.query.filter(Sponsor.name.like("%" + search + "%")).all(): 
            if(not x.is_flagged): sponsors.append({"id" : x.sponsor_id, "name" : x.name})

        return {"campaigns" : campaigns, "influencers" : influencer, "sponsors" : sponsors}
    
class AdminAlterIndustryPage(Resource):

    def post(self, industry_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        industry = Industry.query.filter_by(industry_id=industry_id).first()

        if industry is None:
            try: name = request.json["name"]
            except: return make_response({"error_code" : "ADMIN010", "error_message" : "Name is required"}, 401)

            industry = Industry(name=name)
            db.session.add(industry)
            db.session.commit()

            return make_response({"message" : "Success"}, 200)
        
        else:
            return make_response({"error_code" : "ADMIN011", "error_message" : "Industry already exists"}, 401)

    def delete(self, industry_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "ADMIN001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "ADMIN002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "admin": return make_response({"error_code" : "ADMIN003", "error_message" : "Invalid role"}, 401)

        industry = Industry.query.filter_by(industry_id=industry_id).first()

        if industry is None:
            return make_response({"error_code" : "ADMIN011", "error_message" : "Industry does not exist"}, 401)
        
        else:
            db.session.delete(industry)
            db.session.commit()

            return make_response({"message" : "Success"}, 200)

class AdminStatsPage(Resource):

    
    def get(self):

        return {}

# class InfluencerHome(Resource):

#     def get(self):

#         return send_file("../frontend2/templates/influencer.html")

class InfluencerHomePage(Resource):

    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        active_campaigns = []
        new_requests = []
        
        for x in Campaign.query.filter_by(assigned_to=influencer.influencer_id).all():
            if x.completion_percent < 100:
                active_campaigns.append({"id" : x.campaign_id, "name" : x.name, "completion_percent" : x.completion_percent, "is_flagged" : x.is_flagged})

        for x in AdRequest.query.filter_by(influencer_id=influencer.influencer_id, status="pending").all():
            if(x.campaign.assigned_to is None):
                new_requests.append({"id" : x.campaign_id, "name" : x.campaign.sponsor.name, "sponsor_updated" : x.sponsor_updated})
            else:
                db.session.delete(x)

        response_data = {
            "name": influencer.name,
            "reach": influencer.reach,
            "profile_pic": b64encode(influencer.profile_pic).decode(),
            "earnings": influencer.earnings,
            "is_flagged": influencer.is_flagged,
            "industry": influencer.industry.name,
            "active_campaigns": active_campaigns,
            "new_requests": new_requests,
            "instagram_id": influencer.instagram_id,
            "contact": influencer.contact
        }

        db.session.commit()

        def generate():
            yield json.dumps(response_data)

        return Response(
            stream_with_context(generate()),
            mimetype='application/json',
            headers={
                'Connection': 'keep-alive',
                'Transfer-Encoding': 'chunked',
                'Cache-Control': 'no-cache'
            }
        )

class InfluencerAdRequestViewPage(Resource):

    def get(self, campaign_id):

        session_id   = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "INFLUENCER005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        ad_request = AdRequest.query.filter_by(campaign_id=campaign_id, influencer_id=influencer.influencer_id).first()

        if ad_request is None: return make_response({"error_code" : "ADREQUEST001", "error_message" : "Ad Request does not exist"}, 401)
        if ad_request.campaign.assigned_to is not None and ad_request.campaign.assigned_to != influencer.influencer_id: return make_response({"error_code" : "INFLUENCER011", "error_message" : "This Campaign is assigned to other user"}, 401)
        if ad_request.campaign.sponsor.industry_id != influencer.industry_id: return make_response({"error_code" : "INFLUENCER012", "error_message" : "Industry mismatch"}, 401)

        response = {"campaign_id" : campaign_id, "name" : ad_request.campaign.name, "requirements" : ad_request.requirements, "payment_amount" : ad_request.payment_amount, "sponsor_updated" : ad_request.sponsor_updated, "contact" : ad_request.campaign.contact}
        ad_request.sponsor_updated = 0

        db.session.commit()
        return response

    def post(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        try: payment_amount = request.json["payment_amount"]    
        except: return make_response({"error_code" : "INFLUENCER006", "error_message" : "Payment amount is required"}, 401)

        try: requirements = request.json["requirements"]
        except: return make_response({"error_code" : "INFLUENCER007", "error_message" : "Requirements are required"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "INFLUENCER005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        try: status = request.json["status"]
        except: return make_response({"error_code" : "INFLUENCER010", "error_message" : "Status is required"}, 401)

        ad_request = AdRequest.query.filter_by(campaign_id=campaign_id, influencer_id=influencer.influencer_id).first()

        if ad_request is None: 

            ad_request = AdRequest(campaign_id=campaign_id, influencer_id=influencer.influencer_id, requirements=requirements, payment_amount=payment_amount, status="pending", influencer_updated=1)
            db.session.add(ad_request)
            db.session.commit()

            return make_response({"message" : "Success"}, 200)

        if ad_request.campaign.assigned_to != influencer.influencer_id and ad_request.campaign.assigned_to is not None: 
            return make_response({"error_code" : "INFLUENCER011", "error_message" : "This Campaign is assigned to other user"}, 401)

        if(ad_request.status == "pending"):
            if(status == "accepted"): 
                if(ad_request.influencer_updated == 0): 
                    if(ad_request.campaign.assigned_to is None):
                        ad_request.campaign.assigned_to = influencer.influencer_id
                        ad_request.status = status
                        ad_request.campaign.spent = ad_request.payment_amount
                        ad_request.campaign.payment_status = 1
                        ad_request.campaign.sponsor.spent = ad_request.payment_amount

                    else: return make_response({"error_code" : "INFLUENCER014", "error_message" : "This Campaign is already undertaken by someone else"}, 401)

                else: return make_response({"error_code" : "INFLUENCER014", "error_message" : "You cannot accept a camapign which you updated"}, 401)

            elif(status == "rejected"): 
                ad_request.status = status
                db.session.delete(ad_request)
            else:
                ad_request.payment_amount = payment_amount
                ad_request.requirements = requirements
                ad_request.influencer_updated = 1 

        else:
            return make_response({"error_code" : "INFLUENCER013", "error_message" : "You cannot update a campaign which is already accepted/rejected"}, 401)

        db.session.commit()

        return make_response({"message" : "Success"}, 200)
    
class InfluencerCampaignViewPage(Resource):
    
    def get(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "INFLUENCER005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()
        if campaign is None: return make_response({"error_code" : "CAMPAIGN001", "error_message" : "Campaign does not exist"}, 401)

        if campaign.visibility == "private": return make_response({"error_code" : "CAMPAIGN002", "error_message" : "Campaign is private"}, 401)
        if campaign.assigned_to != influencer.influencer_id and campaign.assigned_to is not None: return make_response({"error_code" : "INFLUENCER009", "error_message" : "Influencer is not assigned to this campaign"}, 401)

        return {"campaign_id" : campaign_id, "sponsor_id" : campaign.sponsor_id, "name" : campaign.name, "budget": campaign.budget, "sponsor_name" : campaign.sponsor.name, "description" : campaign.description, "start_date" : campaign.start_date, "end_date" : campaign.end_date, "goal" : campaign.goal, "contact" : campaign.contact}
    
    def post(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "INFLUENCER005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        try: completion_percent = int(request.json["completion_percent"])
        except: return make_response({"error_code" : "INFLUENCER008", "error_message" : "Completion percent is required"}, 401)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()
        if campaign is None: return make_response({"error_code" : "CAMPAIGN001", "error_message" : "Campaign does not exist"}, 401)
        if campaign.assigned_to != influencer.influencer_id: return make_response({"error_code" : "INFLUENCER009", "error_message" : "Influencer is not assigned to this campaign"}, 401)        

        if(campaign.completion_percent > completion_percent): return make_response({"error_code" : "CAMPAIGN003", "error_message" : "Completion percent cannot be decreased"}, 401)
        if(campaign.completion_percent > 100): return make_response({"error_code" : "CAMPAIGN004", "error_message" : "Completion percent cannot be greater than 100"}, 401)

        campaign.completion_percent = completion_percent

        if campaign.completion_percent == 100:
            influencer.earnings += campaign.spent 
            influencer.ads_completed += 1

        db.session.commit()

        return make_response({"message" : "Success"}, 200)
    
class InfluencerFindPage(Resource):
    
    def get(self, search):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "INFLUENCER001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "INFLUENCER002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "influencer": return make_response({"error_code" : "INFLUENCER003", "error_message" : "Invalid role"}, 401)

        influencer = Influencer.query.filter_by(influencer_id=user.id).first()
        if influencer is None: return make_response({"error_code" : "INFLUENCER004", "error_message" : "Influencer does not exist"}, 401)

        campaigns = []

        for x in Campaign.query.filter(Campaign.name.like("%" + search + "%"), Campaign.sponsor.has(Sponsor.industry_id == influencer.industry_id)).all(): 
            if x.is_flagged == 0 and x.visibility == "public" and x.assigned_to is None: 
                ad_request = AdRequest.query.filter_by(campaign_id=x.campaign_id, influencer_id=influencer.influencer_id).first()
                if ad_request is None:
                    campaigns.append({"id" : x.campaign_id, "name" : x.name})

        return {"campaigns" : campaigns}
    
class InfluencerStatsPage(Resource):

    
    def get(self):

        return {}

# class SponsorHome(Resource):

#     def get(self):

#         return send_file("../frontend2/templates/sponsor.html")

class SponsorHomePage(Resource):
    
    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        active_campaigns = []
        new_requests = []

        for x in Campaign.query.filter_by(sponsor_id=sponsor.sponsor_id).all():
            if(x.completion_percent < 100):
                active_campaigns.append({"id" : x.campaign_id, "name" : x.name, "completion_percent" : x.completion_percent, "is_flagged" : x.is_flagged})

        for x in AdRequest.query.filter_by(status="pending").all():
            if x.campaign.sponsor_id == sponsor.sponsor_id:
                if(x.campaign.assigned_to is None):
                    new_requests.append({"id" : x.campaign_id, "name" : x.influencer.name, "influencer_updated" : x.influencer_updated, "influencer_id" : x.influencer_id})
                else:
                    db.session.delete(x)


        data = {
            "name": sponsor.name,
            "is_flagged": sponsor.is_flagged,
            "active_campaigns": active_campaigns,
            "new_requests": new_requests,
            "contact": sponsor.contact,
            "profile_pic": b64encode(sponsor.profile_pic).decode(),
            "budget": sponsor.budget,
            "spent": sponsor.spent
        }

        db.session.commit()

        def generate():
            yield json.dumps(data)

        return Response(
            stream_with_context(generate()),
            mimetype='application/json',
            headers={
                'Connection': 'keep-alive',
                'Transfer-Encoding': 'chunked',
                'Cache-Control': 'no-cache'
            }
        )

class SponsorCampaignList(Resource):
    
    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        assigned_campaigns = []
        unassigned_campaigns = []

        for x in Campaign.query.filter_by(sponsor_id=sponsor.sponsor_id).all(): 
            if(x.assigned_to is not None): 
                assigned_campaigns.append({"id" : x.campaign_id, "name" : x.name, "completion_percent" : x.completion_percent, "is_flagged" : x.is_flagged})
            else:
                unassigned_campaigns.append({"id" : x.campaign_id, "name" : x.name, "completion_percent" : x.completion_percent, "is_flagged" : x.is_flagged})

        return {"assigned_campaigns" : assigned_campaigns, "unassigned_campaigns" : unassigned_campaigns}
    
class SponsorCampaignView(Resource):
    
    def get(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "SPONSOR005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()
        if campaign is None: return make_response({"error_code" : "CAMPAIGN001", "error_message" : "Campaign does not exist"}, 401)

        if campaign.sponsor_id != sponsor.sponsor_id: return make_response({"error_code" : "SPONSOR006", "error_message" : "Campaign does not belong to sponsor"}, 401)

        assigned_to = None
        if campaign.assigned_to is not None: assigned_to = campaign.influencer.name

        return {"campaign_id" : campaign_id, "sponsor_id" : campaign.sponsor_id, "name" : campaign.name, "description" : campaign.description, "start_date" : campaign.start_date, "end_date" : campaign.end_date, "budget" : campaign.budget, "visibility" : campaign.visibility, "goal" : campaign.goal, "assigned_to" : assigned_to, "payment_status" : campaign.payment_status, "is_flagged" : campaign.is_flagged, "contact" : campaign.contact}
    
    def post(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "SPONSOR005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        try: name = request.json["name"]
        except: return make_response({"error_code" : "SPONSOR007", "error_message" : "Name is required"}, 401)

        try: description = request.json["description"]
        except: return make_response({"error_code" : "SPONSOR008", "error_message" : "Description is required"}, 401)

        try: start_date = request.json["start_date"]
        except: return make_response({"error_code" : "SPONSOR009", "error_message" : "Start date is required"}, 401)

        try: end_date = request.json["end_date"]
        except: return make_response({"error_code" : "SPONSOR010", "error_message" : "End date is required"}, 401)

        try: budget = request.json["budget"]
        except: return make_response({"error_code" : "SPONSOR011", "error_message" : "Budget is required"}, 401)

        try: visibility = request.json["visibility"]
        except: return make_response({"error_code" : "SPONSOR012", "error_message" : "Visibility is required"}, 401)

        try: goal = request.json["goal"]
        except: return make_response({"error_code" : "SPONSOR013", "error_message" : "Goal is required"}, 401)

        try: contact = request.json["contact"]
        except: return make_response({"error_code" : "SPONSOR014", "error_message" : "Contact is required"}, 401)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()

        if campaign is None: 
            current_utc = datetime.now(timezone.utc)
            campaign = Campaign(sponsor_id=sponsor.sponsor_id, name=name, description=description, start_date=start_date, end_date=end_date, budget=budget, visibility=visibility, goal=goal, contact=contact, created_year=current_utc.year, created_month=current_utc.month)
            db.session.add(campaign)
            db.session.commit()
            return make_response({"message" : "Success"}, 200)
        
        if campaign.sponsor_id != sponsor.sponsor_id: return make_response({"error_code" : "SPONSOR006", "error_message" : "Campaign does not belong to sponsor"}, 401) 

        campaign.name = name
        campaign.description = description
        campaign.start_date = start_date
        campaign.end_date = end_date
        campaign.budget = budget
        campaign.visibility = visibility
        campaign.goal = goal
        campaign.contact = contact

        db.session.commit()

        return make_response({"message" : "Success"}, 200)

    def delete(self, campaign_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "SPONSOR005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()

        if campaign is None: return make_response({"error_code" : "SPONSOR015", "error_message" : "Campaign does not exist"}, 401)
        if campaign.sponsor_id != sponsor.sponsor_id: return make_response({"error_code" : "SPONSOR006", "error_message" : "Campaign does not belong to sponsor"}, 401)

        if campaign.assigned_to is not None: return make_response({"error_code" : "SPONSOR016", "error_message" : "Campaign is already assigned"}, 401)

        for ad_request in AdRequest.query.filter_by(campaign_id=campaign_id).all():
            db.session.delete(ad_request)

        db.session.delete(campaign)
        db.session.commit()

        return make_response({"message" : "Success"}, 200)
    
class SponsorCampaignSheet(Resource):

    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        send_campaign_sheet.delay(sponsor.sponsor_id, sponsor.email)
        
        return make_response({"message": "Export job started. You will receive an email once it's complete."}, 202)

class SponsorInfluencerList(Resource):
    
    def get(self, search):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        influencers = []

        for x in Influencer.query.filter(Influencer.name.like("%" + search + "%"), Influencer.industry_id==sponsor.industry_id).all(): 
            if x.is_flagged == 0: 
                influencers.append({"id" : x.influencer_id, "name" : x.name, "followers_count" : x.followers_count})

        return {"influencers" : influencers}
    
class SponsorInfluencerView(Resource):
    
    def get(self, influencer_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if influencer_id == "" or influencer_id is None: return make_response({"error_code" : "SPONSOR016", "error_message" : "Influencer ID is required"}, 401)
        else: influencer_id = int(influencer_id)

        influencer = Influencer.query.filter_by(influencer_id=influencer_id).first()
        if influencer is None: return make_response({"error_code" : "SPONSOR017", "error_message" : "Influencer does not exist"}, 401)
        if influencer.industry_id != sponsor.industry_id: return make_response({"error_code" : "SPONSOR018", "error_message" : "Industry mismatch"}, 401)

        def generate():
            data = {
                "influencer_id": influencer_id,
                "name": influencer.name,
                "followers_count": influencer.followers_count,
                "profile_pic": b64encode(influencer.profile_pic).decode(),
                "instagram_id": influencer.instagram_id,
                "contact": influencer.contact,
                "ads_completed": influencer.ads_completed
            }
            yield json.dumps(data)

        return Response(
            stream_with_context(generate()),
            mimetype='application/json',
            headers={
                'Connection': 'keep-alive',
                'Transfer-Encoding': 'chunked',
                'Cache-Control': 'no-cache'
            }
        )

class SponsorAdRequestView(Resource):

    def get(self, campaign_id, influencer_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "SPONSOR005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)
        
        if influencer_id == "" or influencer_id is None: return make_response({"error_code" : "SPONSOR019", "error_message" : "Influencer ID is required"}, 401)
        else: influencer_id = int(influencer_id)

        ad_request = AdRequest.query.filter_by(campaign_id=campaign_id, influencer_id=influencer_id).first()

        if ad_request is None: return make_response({"error_code" : "ADREQUEST001", "error_message" : "Ad Request does not exist"}, 401)
        if ad_request.campaign.sponsor_id != sponsor.sponsor_id: return make_response({"error_code" : "SPONSOR020", "error_message" : "Ad Request does not belong to sponsor"}, 401)

        response = {"campaign_id" : campaign_id, "influencer_id" : influencer_id, "name" : ad_request.campaign.name, "requirements" : ad_request.requirements, "payment_amount" : ad_request.payment_amount, "influencer_updated" : ad_request.influencer_updated, "contact" : ad_request.influencer.contact}
        
        ad_request.influencer_updated = 0
        db.session.commit()

        return response

    def post(self, campaign_id, influencer_id):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "SPONSOR001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "SPONSOR002", "error_message" : "Invalid session"}, 401)

        user = Login.query.filter_by(username=session.username).first()
        if user.role != "sponsor": return make_response({"error_code" : "SPONSOR003", "error_message" : "Invalid role"}, 401)

        sponsor = Sponsor.query.filter_by(sponsor_id=user.id).first()
        if sponsor is None: return make_response({"error_code" : "SPONSOR004", "error_message" : "Sponsor does not exist"}, 401)

        if campaign_id == "" or campaign_id is None: return make_response({"error_code" : "SPONSOR005", "error_message" : "Campaign ID is required"}, 401)
        else: campaign_id = int(campaign_id)

        if influencer_id == "" or influencer_id is None: return make_response({"error_code" : "SPONSOR019", "error_message" : "Influencer ID is required"}, 401)
        else: influencer_id = int(influencer_id)

        try: payment_amount = request.json["payment_amount"]
        except: return make_response({"error_code" : "SPONSOR006", "error_message" : "Payment amount is required"}, 401)

        try: requirements = request.json["requirements"]
        except: return make_response({"error_code" : "SPONSOR007", "error_message" : "Requirements are required"}, 401)

        try: status = request.json["status"]
        except: return make_response({"error_code" : "SPONSOR008", "error_message" : "Status is required"}, 401)

        ad_request = AdRequest.query.filter_by(campaign_id=campaign_id, influencer_id=influencer_id).first()

        if ad_request is None: 

            ad_request = AdRequest(campaign_id=campaign_id, influencer_id=influencer_id, requirements=requirements, payment_amount=payment_amount, status="pending", sponsor_updated=1)
            db.session.add(ad_request)
            db.session.commit()

            return make_response({"message" : "Success"}, 200)
        
        if ad_request.campaign.sponsor_id != sponsor.sponsor_id: return make_response({"error_code" : "SPONSOR020", "error_message" : "Ad Request does not belong to sponsor"}, 401)

        if(ad_request.status == "pending"):
            if(status == "accepted"):
                if(ad_request.sponsor_updated == 0):
                    if(ad_request.campaign.assigned_to is None):
                        ad_request.campaign.assigned_to = influencer_id
                        ad_request.status = status
                        ad_request.campaign.spent = ad_request.payment_amount
                        ad_request.campaign.payment_status = 1
                        ad_request.campaign.sponsor.spent = ad_request.payment_amount

                    else:
                        db.session.delete(ad_request)
                        db.session.commit()
                        return make_response({"error_code" : "SPONSOR014", "error_message" : "This Campaign is already undertaken by someone else"}, 401)

                else: return make_response({"error_code" : "SPONSOR015", "error_message" : "You cannot accept a camapign which you updated"}, 401)

            elif(status == "rejected"): 
                ad_request.status = status
                db.session.delete(ad_request)

            else:
                ad_request.payment_amount = payment_amount
                ad_request.requirements = requirements
                ad_request.sponsor_updated = 1
        
        else:
            return make_response({"error_code" : "SPONSOR021", "error_message" : "You cannot update a campaign which is already accepted/rejected"}, 401)

        db.session.commit()

        return make_response({"message" : "Success"}, 200)

class SponsorStatsPage(Resource):

    
    def get(self):

        return {}
    
class LogoutPage(Resource):

    def get(self):

        session_id = request.headers.get("Authorization")
        if session_id is None or session_id == "": return make_response({"error_code" : "LOGOUT001", "error_message" : "Session ID is required"}, 401)

        session = Session.query.filter_by(session_id=session_id).first()

        if session is None: return make_response({"error_code" : "LOGOUT002", "error_message" : "Invalid session"}, 401)

        db.session.delete(session)
        db.session.commit()

        return make_response({"message" : "Success"}, 200)


# api.add_resource(HomePage, "/")
api.add_resource(LoginPage, "/login")
api.add_resource(CreateAccountPage, "/create_account")
api.add_resource(Industries, "/industries")

# api.add_resource(AdminHome, "/admin")
api.add_resource(AdminHomePage, "/admin/home")
api.add_resource(AdminCampaignViewPage, "/admin/campaign/view/<int:campaign_id>")
api.add_resource(AdminInfluencerViewPage, "/admin/influencer/view/<int:influencer_id>")
api.add_resource(AdminSponsorViewPage, "/admin/sponsor/view/<int:sponsor_id>")
api.add_resource(AdminFlag, "/admin/flag")
api.add_resource(AdminFindPage, "/admin/find/<string:search>")  
api.add_resource(AdminAlterIndustryPage, "/admin/industry/<int:industry_id>")
api.add_resource(AdminStatsPage, "/admin/stats")

# api.add_resource(InfluencerHome, "/influencer")
api.add_resource(InfluencerHomePage, "/influencer/home")
api.add_resource(InfluencerAdRequestViewPage, "/influencer/ad_request/view/<int:campaign_id>")
api.add_resource(InfluencerCampaignViewPage, "/influencer/campaign/view/<int:campaign_id>")
api.add_resource(InfluencerFindPage, "/influencer/find/<string:search>")
api.add_resource(InfluencerStatsPage, "/influencer/stats")

# api.add_resource(SponsorHome, "/sponsor")
api.add_resource(SponsorHomePage, "/sponsor/home")
api.add_resource(SponsorCampaignList, "/sponsor/campaign")
api.add_resource(SponsorCampaignSheet, "/sponsor/campaign/sheet")
api.add_resource(SponsorCampaignView, "/sponsor/campaign/view/<int:campaign_id>")
api.add_resource(SponsorInfluencerList, "/sponsor/influencer/<string:search>")
api.add_resource(SponsorInfluencerView, "/sponsor/influencer/view/<int:influencer_id>")
api.add_resource(SponsorAdRequestView, "/sponsor/ad_request/view/<int:campaign_id>/<int:influencer_id>")
api.add_resource(SponsorStatsPage, "/sponsor/stats")

api.add_resource(LogoutPage, "/logout")

if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_PORT", "5001")),
        debug=os.getenv("FLASK_DEBUG", "1") == "1"
    )


    