from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import asc

db = SQLAlchemy()

class AdRequest(db.Model):
    __tablename__ = 'ad_request'

    request_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.campaign_id'), nullable=False)
    influencer_id = db.Column(db.Integer, db.ForeignKey('influencer.influencer_id'), nullable=False)
    requirements = db.Column(db.Text)
    payment_amount = db.Column(db.Integer, nullable=False)
    status = db.Column(db.Text, db.CheckConstraint("status IN ('pending', 'accepted', 'rejected')"), nullable=False, default='pending', server_default='pending')
    influencer_updated = db.Column(db.Integer, db.CheckConstraint("influencer_updated IN (0, 1)"), nullable=False, default=0, server_default='0')
    sponsor_updated = db.Column(db.Integer, db.CheckConstraint("sponsor_updated IN (0, 1)"), nullable=False, default=0, server_default='0')

    campaign = db.relationship('Campaign', backref='ad_request')
    influencer = db.relationship('Influencer', backref='ad_request')

    __table_args__ = (
        db.Index("ad_request_index", asc("campaign_id")),
        db.Index("ad_request_influencer_index", asc("influencer_id"))
    )

class Admin(db.Model):
    __tablename__ = 'admin'

    admin_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)


class Campaign(db.Model):
    __tablename__ = 'campaign'

    campaign_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sponsor_id = db.Column(db.Integer, db.ForeignKey('sponsor.sponsor_id'), nullable=False)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False)
    start_date = db.Column(db.Text, nullable=False)
    end_date = db.Column(db.Text)
    budget = db.Column(db.Integer, nullable=False)
    spent = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    visibility = db.Column(db.Text, db.CheckConstraint("visibility IN ('public', 'private')"), nullable=False, default='public', server_default='public')
    goal = db.Column(db.Text, nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey('influencer.influencer_id'))
    payment_status = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    is_flagged = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    completion_percent = db.Column(db.Integer, db.CheckConstraint("completion_percent BETWEEN 0 AND 100"), nullable=False, default=0, server_default='0')
    contact = db.Column(db.Text, nullable=False)
    created_year = db.Column(db.Integer, nullable=False)
    created_month = db.Column(db.Integer, nullable=False)

    sponsor = db.relationship('Sponsor', backref='campaign')
    influencer = db.relationship('Influencer', backref='campaign')

    __table_args__ = (
        db.Index("campaign_index", asc("campaign_id")),
    )

class Influencer(db.Model):
    __tablename__ = 'influencer'

    influencer_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)
    instagram_id = db.Column(db.Text, nullable=False)
    reach = db.Column(db.Text, db.CheckConstraint("reach IN ('high', 'medium', 'low')"), nullable=False, default='low', server_default='low')
    followers_count = db.Column(db.Integer, nullable=False)
    ads_completed = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    profile_pic = db.Column(db.LargeBinary, nullable=False)
    earnings = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    upi_id = db.Column(db.Text, nullable=False)
    is_flagged = db.Column(db.Integer, db.CheckConstraint("is_flagged IN (0, 1)"), nullable=False, default=0, server_default='0')
    industry_id = db.Column(db.Integer, db.ForeignKey('industries.industry_id'), nullable=False)
    contact = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, nullable=False)

    industry = db.relationship('Industry', backref='influencer')

    __table_args__ = (
        db.Index("influencer_index", asc("influencer_id")),
    )

class Industry(db.Model):
    __tablename__ = 'industries'

    industry_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)

class Login(db.Model):
    __tablename__ = 'login'

    username = db.Column(db.Text, primary_key=True, nullable=False)
    hash = db.Column(db.Text, nullable=False)
    id = db.Column(db.Integer, nullable=False)
    role = db.Column(db.Text, nullable=False)

    __table_args__ = (
        db.Index("login_index", asc("username")),
    )

class Sponsor(db.Model):
    __tablename__ = 'sponsor'

    sponsor_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)
    industry_id = db.Column(db.Integer, db.ForeignKey('industries.industry_id'), nullable=False)
    budget = db.Column(db.Integer, nullable=False)
    spent = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    is_flagged = db.Column(db.Integer, db.CheckConstraint("is_flagged IN (0, 1)"), nullable=False, default=0, server_default='0')
    contact = db.Column(db.Text, nullable=False)
    profile_pic = db.Column(db.LargeBinary, nullable=False)
    email = db.Column(db.Text, nullable=False)

    industry = db.relationship('Industry', backref='sponsor')

    __table_args__ = (
        db.Index("sponsor_index", asc("sponsor_id")),
        db.Index("sponsor_industry_index", asc("industry_id"))
    )

class Session(db.Model):
    __tablename__ = 'session'

    session_id = db.Column(db.Text, primary_key=True, nullable=False)
    username = db.Column(db.Text, db.ForeignKey('login.username'), nullable=False)

    login = db.relationship('Login', backref='session')
