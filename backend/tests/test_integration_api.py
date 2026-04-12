import pytest


@pytest.mark.integration
def test_login_then_sponsor_home_flow(app_module, app_client, make_password_hash, parse_response_json):
    db = app_module.db
    Industry = app_module.Industry
    Sponsor = app_module.Sponsor
    Influencer = app_module.Influencer
    Campaign = app_module.Campaign
    AdRequest = app_module.AdRequest
    Login = app_module.Login

    username = "sponsor_integration"
    password = "pass123"

    with app_module.app.app_context():
        industry = Industry(name="fashion")
        db.session.add(industry)
        db.session.flush()

        sponsor = Sponsor(
            name="Sponsor Integration",
            industry_id=industry.industry_id,
            budget=5000,
            contact="9999999999",
            profile_pic=b"sponsor-pic",
            email="sponsor.integration@example.com",
        )
        influencer = Influencer(
            name="Influencer Integration",
            instagram_id="influencer_integration",
            reach="medium",
            followers_count=5500,
            profile_pic=b"influencer-pic",
            upi_id="integration@upi",
            industry_id=industry.industry_id,
            contact="8888888888",
            email="influencer.integration@example.com",
        )
        db.session.add_all([sponsor, influencer])
        db.session.flush()

        campaign = Campaign(
            sponsor_id=sponsor.sponsor_id,
            name="Integration Campaign",
            description="Integration test campaign",
            start_date="2026-04-01",
            end_date="2026-04-30",
            budget=1500,
            goal="Brand awareness",
            contact="9999999999",
            created_year=2026,
            created_month=4,
        )
        db.session.add(campaign)
        db.session.flush()

        ad_request = AdRequest(
            campaign_id=campaign.campaign_id,
            influencer_id=influencer.influencer_id,
            requirements="1 post",
            payment_amount=400,
            status="pending",
            influencer_updated=0,
            sponsor_updated=1,
        )
        db.session.add(ad_request)

        db.session.add(
            Login(
                username=username,
                hash=make_password_hash(username, password),
                id=sponsor.sponsor_id,
                role="sponsor",
            )
        )
        db.session.commit()

    login_response = app_client.post(
        "/login", json={"username": username, "password": password}
    )

    assert login_response.status_code == 200
    login_payload = parse_response_json(login_response)
    assert login_payload["role"] == "sponsor"

    sponsor_home_response = app_client.get(
        "/sponsor/home", headers={"Authorization": login_payload["session_id"]}
    )

    assert sponsor_home_response.status_code == 200
    sponsor_home_payload = parse_response_json(sponsor_home_response)
    assert sponsor_home_payload["name"] == "Sponsor Integration"
    assert len(sponsor_home_payload["active_campaigns"]) == 1
    assert len(sponsor_home_payload["new_requests"]) == 1


@pytest.mark.integration
def test_login_then_influencer_home_flow(app_module, app_client, make_password_hash, parse_response_json):
    db = app_module.db
    Industry = app_module.Industry
    Sponsor = app_module.Sponsor
    Influencer = app_module.Influencer
    Campaign = app_module.Campaign
    AdRequest = app_module.AdRequest
    Login = app_module.Login

    username = "influencer_integration"
    password = "pass123"

    with app_module.app.app_context():
        industry = Industry(name="fashion")
        db.session.add(industry)
        db.session.flush()

        sponsor = Sponsor(
            name="Sponsor For Influencer",
            industry_id=industry.industry_id,
            budget=6000,
            contact="9999999990",
            profile_pic=b"sponsor-pic",
            email="sponsor.for.influencer@example.com",
        )
        influencer = Influencer(
            name="Influencer Main",
            instagram_id="influencer_main",
            reach="high",
            followers_count=12000,
            profile_pic=b"influencer-pic",
            upi_id="influencer@upi",
            industry_id=industry.industry_id,
            contact="7777777777",
            email="influencer.main@example.com",
        )
        db.session.add_all([sponsor, influencer])
        db.session.flush()

        campaign = Campaign(
            sponsor_id=sponsor.sponsor_id,
            name="Influencer Integration Campaign",
            description="Campaign for influencer integration test",
            start_date="2026-04-01",
            end_date="2026-04-30",
            budget=2000,
            goal="Sales",
            contact="9999999990",
            assigned_to=influencer.influencer_id,
            created_year=2026,
            created_month=4,
        )
        db.session.add(campaign)
        db.session.flush()

        ad_request = AdRequest(
            campaign_id=campaign.campaign_id,
            influencer_id=influencer.influencer_id,
            requirements="2 stories",
            payment_amount=500,
            status="pending",
            influencer_updated=0,
            sponsor_updated=1,
        )
        db.session.add(ad_request)

        db.session.add(
            Login(
                username=username,
                hash=make_password_hash(username, password),
                id=influencer.influencer_id,
                role="influencer",
            )
        )
        db.session.commit()

    login_response = app_client.post(
        "/login", json={"username": username, "password": password}
    )

    assert login_response.status_code == 200
    login_payload = parse_response_json(login_response)
    assert login_payload["role"] == "influencer"

    influencer_home_response = app_client.get(
        "/influencer/home", headers={"Authorization": login_payload["session_id"]}
    )

    assert influencer_home_response.status_code == 200
    influencer_home_payload = parse_response_json(influencer_home_response)
    assert influencer_home_payload["name"] == "Influencer Main"
    assert len(influencer_home_payload["active_campaigns"]) == 1
