import pytest


@pytest.mark.regression
def test_influencer_home_no_detached_instance_after_commit(app_module, app_client, make_password_hash, parse_response_json):
    db = app_module.db
    Industry = app_module.Industry
    Sponsor = app_module.Sponsor
    Influencer = app_module.Influencer
    Campaign = app_module.Campaign
    AdRequest = app_module.AdRequest
    Login = app_module.Login
    Session = app_module.Session

    with app_module.app.app_context():
        industry = Industry(name="fashion")
        db.session.add(industry)
        db.session.flush()

        sponsor = Sponsor(
            name="Sponsor Regression",
            industry_id=industry.industry_id,
            budget=3000,
            contact="9000000000",
            profile_pic=b"sponsor",
            email="sponsor.regression@example.com",
        )
        influencer = Influencer(
            name="Influencer Regression",
            instagram_id="influencer_regression",
            reach="low",
            followers_count=1800,
            profile_pic=b"influencer",
            upi_id="regression@upi",
            industry_id=industry.industry_id,
            contact="8111111111",
            email="influencer.regression@example.com",
        )
        other_influencer = Influencer(
            name="Other Influencer",
            instagram_id="other_influencer",
            reach="low",
            followers_count=2000,
            profile_pic=b"other",
            upi_id="other@upi",
            industry_id=industry.industry_id,
            contact="8222222222",
            email="other.influencer@example.com",
        )
        db.session.add_all([sponsor, influencer, other_influencer])
        db.session.flush()

        active_campaign = Campaign(
            sponsor_id=sponsor.sponsor_id,
            name="Active Campaign",
            description="Active for influencer",
            start_date="2026-04-01",
            end_date="2026-04-30",
            budget=1000,
            goal="Reach",
            contact="9000000000",
            assigned_to=influencer.influencer_id,
            created_year=2026,
            created_month=4,
        )
        stale_campaign = Campaign(
            sponsor_id=sponsor.sponsor_id,
            name="Stale Campaign",
            description="Should remove stale pending request",
            start_date="2026-04-01",
            end_date="2026-04-30",
            budget=1000,
            goal="Reach",
            contact="9000000000",
            assigned_to=other_influencer.influencer_id,
            created_year=2026,
            created_month=4,
        )
        db.session.add_all([active_campaign, stale_campaign])
        db.session.flush()

        stale_request = AdRequest(
            campaign_id=stale_campaign.campaign_id,
            influencer_id=influencer.influencer_id,
            requirements="stale",
            payment_amount=250,
            status="pending",
            influencer_updated=0,
            sponsor_updated=0,
        )
        db.session.add(stale_request)

        username = "influencer_regression"
        db.session.add(
            Login(
                username=username,
                hash=make_password_hash(username, "pass123"),
                id=influencer.influencer_id,
                role="influencer",
            )
        )
        db.session.add(Session(session_id="session-influencer-regression", username=username))
        db.session.commit()

    response = app_client.get(
        "/influencer/home",
        headers={"Authorization": "session-influencer-regression"},
    )

    assert response.status_code == 200
    payload = parse_response_json(response)
    assert payload["name"] == "Influencer Regression"
    assert isinstance(payload["active_campaigns"], list)

    with app_module.app.app_context():
        remaining = app_module.AdRequest.query.filter_by(requirements="stale").first()
        assert remaining is None


@pytest.mark.regression
def test_sponsor_home_no_detached_instance_after_commit(app_module, app_client, make_password_hash, parse_response_json):
    db = app_module.db
    Industry = app_module.Industry
    Sponsor = app_module.Sponsor
    Influencer = app_module.Influencer
    Campaign = app_module.Campaign
    AdRequest = app_module.AdRequest
    Login = app_module.Login
    Session = app_module.Session

    with app_module.app.app_context():
        industry = Industry(name="fashion")
        db.session.add(industry)
        db.session.flush()

        sponsor = Sponsor(
            name="Sponsor Regression",
            industry_id=industry.industry_id,
            budget=4500,
            contact="9444444444",
            profile_pic=b"sponsor",
            email="sponsor.regression@example.com",
        )
        influencer = Influencer(
            name="Influencer Regression",
            instagram_id="inf_regression",
            reach="medium",
            followers_count=7500,
            profile_pic=b"influencer",
            upi_id="sponsor-regression@upi",
            industry_id=industry.industry_id,
            contact="9555555555",
            email="influencer.regression@example.com",
        )
        db.session.add_all([sponsor, influencer])
        db.session.flush()

        stale_campaign = Campaign(
            sponsor_id=sponsor.sponsor_id,
            name="Stale Sponsor Campaign",
            description="Campaign with stale pending request",
            start_date="2026-04-01",
            end_date="2026-04-30",
            budget=1200,
            goal="Traffic",
            contact="9444444444",
            assigned_to=influencer.influencer_id,
            created_year=2026,
            created_month=4,
        )
        db.session.add(stale_campaign)
        db.session.flush()

        stale_request = AdRequest(
            campaign_id=stale_campaign.campaign_id,
            influencer_id=influencer.influencer_id,
            requirements="stale-sponsor",
            payment_amount=300,
            status="pending",
            influencer_updated=1,
            sponsor_updated=0,
        )
        db.session.add(stale_request)

        username = "sponsor_regression"
        db.session.add(
            Login(
                username=username,
                hash=make_password_hash(username, "pass123"),
                id=sponsor.sponsor_id,
                role="sponsor",
            )
        )
        db.session.add(Session(session_id="session-sponsor-regression", username=username))
        db.session.commit()

    response = app_client.get(
        "/sponsor/home",
        headers={"Authorization": "session-sponsor-regression"},
    )

    assert response.status_code == 200
    payload = parse_response_json(response)
    assert payload["name"] == "Sponsor Regression"
    assert isinstance(payload["new_requests"], list)

    with app_module.app.app_context():
        remaining = app_module.AdRequest.query.filter_by(requirements="stale-sponsor").first()
        assert remaining is None
