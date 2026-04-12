<template>
    <div class="row mt-4">
        <div id="main-content" class="col-md-9">
            <h4 id="greeting" class="mb-4">{{ greetingText }}</h4>
            <h5 id="sub-heading1" class="mb-3">Ongoing Campaigns</h5>
            <div id="sub-content1" class="list-group mb-4">
                <!-- Ongoing Campaigns -->
                <div v-for="(campaign, index) in ongoingCampaigns" :key="'campaign-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>
                        Campaign: {{ campaign.id }} | {{ campaign.name }} | Completion Progress:
                        <div style="background-color: #DDDDDC; width: 300px">
                            <div :style="{
                                width: campaign.completion_percent + '%',
                                height: '10px',
                                backgroundColor: '#04AA6C',
                                lineHeight: '10px',
                                color: 'white'
                            }"></div>
                        </div>
                        {{ campaign.completion_percent }}%
                    </div>
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="campaignView(campaign.id)">
                            View
                        </button>
                        <button class="btn btn-danger btn-sm" style="margin: 2px;" @click="flag(campaign.id, 'campaign', true)">
                            Flag
                        </button>
                    </div>
                </div>
            </div>
            <h5 id="sub-heading2" class="mb-3">Flagged Influencers</h5>
            <div id="sub-content2" class="list-group">
                <!-- Flagged Influencers -->
                <div v-for="(influencer, index) in flaggedInfluencers" :key="'influencer-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>
                        Influencer: {{ influencer.id }} | Name: {{ influencer.name }}
                    </div>
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="influencerView(influencer.id)">
                            View
                        </button>
                        <button class="btn btn-success btn-sm" style="margin: 2px;" @click="flag(influencer.id, 'influencer', false)">
                            Remove
                        </button>
                    </div>
                </div>
            </div>
            <h5 id="sub-heading3" class="mb-3">Flagged Sponsors</h5>
            <div id="sub-content3" class="list-group">
                <!-- Flagged Sponsors -->
                <div v-for="(sponsor, index) in flaggedSponsors" :key="'sponsor-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>Sponsor: {{ sponsor.id }} | Name: {{ sponsor.name }}</div>
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="sponsorView(sponsor.id)">
                            View
                        </button>
                        <button class="btn btn-success btn-sm" style="margin: 2px;" @click="flag(sponsor.id, 'sponsor', false)">
                            Remove
                        </button>
                    </div>
                </div>
            </div>
            <h5 id="sub-heading4" class="mb-3">Flagged Campaigns</h5>
            <div id="sub-content4" class="list-group">
                <!-- Flagged Campaigns -->
                <div v-for="(campaign, index) in flaggedCampaigns" :key="'flagged-campaign-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>Campaign: {{ campaign.id }} | Company: {{ campaign.name }}</div>
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="campaignView(campaign.id)">
                            View
                        </button>
                        <button class="btn btn-success btn-sm" style="margin: 2px;" @click="flag(campaign.id, 'campaign', false)">
                            Remove
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Modal 
        :visible="modalVisible" 
        :modalType="modalType" 
        :modalData="modalData" 
        @close="close" 
    />

</template>

<script>
import Modal from '../Modal.vue';

export default {
    name: 'AdminHome',
    components: {
        Modal
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            greetingText: '',
            ongoingCampaigns: [],
            flaggedInfluencers: [],
            flaggedSponsors: [],
            flaggedCampaigns: [],
            modalVisible: false,
            modalType: '',
            modalData: {},
        };
    },
    computed: {
        sessionId() {
            return this.$store.getters.getSessionId;
        },
    },
    created() {
        if (!this.sessionId) {
            this.$router.push('/login');
        } else {
            this.adminHomePage();
        }
    },
    methods: {
        adminHomePage() {
            fetch(`${this.base}/admin/home`, {
                method: 'GET',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) return response.json();
                    else throw new Error(`Error ${response.status}`);
                })
                .then(data => {
                    this.greetingText = `Welcome, ${data.name}`;
                    this.ongoingCampaigns = data.ongoing_campaigns;
                    this.flaggedInfluencers = data.flagged_influencers;;
                    this.flaggedSponsors = data.flagged_sponsors;
                    this.flaggedCampaigns = data.flagged_campaigns;
                })
                .catch(error => console.error(error));
        },
        campaignView(campaignId) {
            fetch(`${this.base}/admin/campaign/view/${campaignId}`, {
                method: 'GET',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) return response.json();
                    else throw new Error(`Error ${response.status}`);
                })
                .then(data => {
                    this.modalType = 'adminCampaignView';
                    this.modalData = {
                        name: data.name,
                        description: data.description,
                        budget: data.budget,
                        start_date: data.start_date,
                        end_date: data.end_date,
                        visibility: data.visibility,
                        assigned_to: data.assigned_to,
                        payment_status: data.payment_status,
                        goal: data.goal,
                        contact: data.contact
                    }
                    this.modalVisible = true;
                })
                .catch(error => console.error(error));
        },
        influencerView(influencerId) {
            fetch(`${this.base}/admin/influencer/view/${influencerId}`, {
                method: 'GET',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) return response.json();
                    else throw new Error(`Error ${response.status}`);
                })
                .then(data => {
                    this.modalType = 'influencerView';
                    this.modalData = {
                        name: data.name,
                        profile_pic: `data:image/png;base64,${data.profile_pic}`,
                        industry: data.industry,
                        followers_count: data.followers_count,
                        ads_completed: data.ads_completed,
                        instagram_id: data.instagram_id,
                        contact: data.contact
                    };
                    this.modalVisible = true;
                })
                .catch(error => console.error(error));
        },
        sponsorView(sponsorId) {
            fetch(`${this.base}/admin/sponsor/view/${sponsorId}`, {
                method: 'GET',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) return response.json();
                    else throw new Error(`Error ${response.status}`);
                })
                .then(data => {
                    this.modalType = 'sponsorView';
                    this.modalData = {
                        name: data.name,
                        profile_pic: `data:image/png;base64,${data.profile_pic}`,
                        industry: data.industry,
                        budget: data.budget,
                        spent: data.spent,
                        contact: data.contact,
                    }
                    this.modalVisible = true;
                })
                .catch(error => console.error(error));
        },
        flag(entityId, entity, flag) {
            fetch(`${this.base}/admin/flag`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    entity: entity,
                    entity_id: entityId,
                    flag: flag
                })
            })
                .then(response => {
                    if (response.ok) return response.json();
                    else throw new Error(`Error ${response.status}`);
                })
                .then(() => {
                    this.alerting(`${entity.charAt(0).toUpperCase() + entity.slice(1)} ${flag ? 'Flagged' : 'Unflagged'}`);
                    this.adminHomePage();
                })
                .catch(error => console.error(error));
        },
        alerting(message) {
            this.modalType = 'message'
            this.modalData = {
                message: message
            }
            this.modalVisible = true;
        },
        close() {
            this.modalVisible = false;
        }
    }
};
</script>

<style scoped>
.list-group-item {
    border-left: 4px solid #6a11cb;
    margin-bottom: 10px;
}

h4,
h5 {
    color: #4a4a4a;
}
</style>