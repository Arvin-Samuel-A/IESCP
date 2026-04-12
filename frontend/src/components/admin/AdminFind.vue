<template>
    <div class="input-group" style="width: 400px; margin: 20px auto; text-align: center;">
        <input type="text" class="form-control" placeholder="Search" v-model="searchQuery" style="width: 280px;" />
        <button class="btn btn-outline-secondary" type="button" @click="search">Search</button>
    </div>
    <h5 id="sub-heading1">Influencers</h5>
    <div class="list-group mb-4">
        <div v-for="(influencer, index) in influencerSearchResults" :key="'influencer-' + index"
            class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
            <div>Influencer: {{ influencer.id }} | Name: {{ influencer.name }}</div>
            <div>
                <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="influencerView(influencer.id)">
                    View
                </button>
                <button class="btn btn-danger btn-sm" style="margin: 2px;" @click="flag(influencer.id, 'influencer', true)">
                    Flag
                </button>
            </div>
        </div>
    </div>
    <h5 id="sub-heading2">Sponsors</h5>
    <div class="list-group mb-4">
        <div v-for="(sponsor, index) in sponsorSearchResults" :key="'sponsor-' + index"
            class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
            <div>Sponsor: {{ sponsor.id }} | Name: {{ sponsor.name }}</div>
            <div>
                <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="sponsorView(sponsor.id)">
                    View
                </button>
                <button class="btn btn-danger btn-sm" style="margin: 2px;" @click="flag(sponsor.id, 'sponsor', true)">
                    Flag
                </button>
            </div>
        </div>
    </div>
    <h5 id="sub-heading3">Campaigns</h5>
    <div class="list-group mb-4">
        <div v-for="(campaign, index) in campaignSearchResults" :key="'campaign-' + index"
            class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
            <div>Campaign: {{ campaign.id }} | Name: {{ campaign.name }}</div>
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
    name: 'AdminFind',
    components: {
        Modal,
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            influencerSearchResults: [],
            sponsorSearchResults: [],
            campaignSearchResults: [],
            searchQuery: '',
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
            this.adminFindPage();
        }
    },
    methods: {
        adminFindPage() {
            fetch(`${this.base}/admin/find/%`, {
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
                    this.influencerSearchResults = data.influencers;
                    this.sponsorSearchResults = data.sponsors;
                    this.campaignSearchResults = data.campaigns;
                })
                .catch(error => console.error(error));
        },
        search() {
            fetch(`${this.base}/admin/find/${this.searchQuery}`, {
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
                    this.influencerSearchResults = data.influencers;
                    this.sponsorSearchResults = data.sponsors;
                    this.campaignSearchResults = data.campaigns;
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
                    this.adminFindPage();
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
.input-group {
    z-index: 1; 
    position: relative;
}
</style>