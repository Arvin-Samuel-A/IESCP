<template>
    <div class="row mt-4">
        <div class="col-md-3">
            <div id="profile-pic" class="text-center">
                <img v-if="profilePicSrc" :src="profilePicSrc" height="120px" width="120px"
                    style="border-radius: 50%; margin-bottom: 20px;" />
            </div>
            <p id="budget" class="text-center">{{ budgetText }}</p>
            <p id="spent" class="text-center">{{ spentText }}</p>
        </div>
        <div id="main-content" class="col-md-9">
            <h4 id="greeting" class="mb-4">{{ greetingText }}</h4>
            <h5 id="sub-heading1" class="mb-3" v-html="subHeading1"></h5>
            <div id="sub-content1" class="list-group mb-4">
                <!-- Active Campaigns -->
                <div v-for="(campaign, index) in activeCampaigns" :key="'active-' + index"  :style="{border : campaign.is_flagged ? '2px solid red' : 'none'}"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>
                        Campaign: {{ campaign.id }} | {{ campaign.name }} | Completion Progress:
                        <div :style="{
                            backgroundColor: '#DDDDDC',
                            width: '300px',
                            pointerEvents: campaign.is_flagged ? 'none' : 'auto'
                        }">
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
                        <button class="btn btn-warning btn-sm" @click="campaignView(campaign.id)">
                            View
                        </button>
                    </div>
                </div>
            </div>
            <h5 id="sub-heading2" class="mb-3">{{ subHeading2 }}</h5>
            <div id="sub-content2" class="list-group">
                <!-- New Requests -->
                <div v-for="(request, index) in newRequests" :key="'request-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    <div>Campaign: {{ request.id }} | Influencer: {{ request.name }}</div>
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;"
                            @click="adView(request.id, request.influencer_id)">View</button>
                        <button class="btn btn-success btn-sm" style="margin: 2px;"
                            @click="adAccept(request.id, request.influencer_id)">Accept</button>
                        <button class="btn btn-danger btn-sm" style="margin: 2px;"
                            @click="adReject(request.id, request.influencer_id)">Reject</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Modal 
    :visible="modalVisible"
    :modalType="modalType"
    :modalData="modalData"
    @update-ad="updateAd"
    @close="close"
    />
</template>

<script>
import Modal from '../Modal.vue';

export default {
    name: 'SponsorHome',
    components: {
        Modal
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            profilePicSrc: '',
            budgetText: '',
            spentText: '',
            greetingText: '',
            subHeading1: '',
            subHeading2: '',
            activeCampaigns: [],
            newRequests: [],
            modalVisible: false,
            modalType: '',
            modalData: {},
            influencerId: -1,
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
            this.sponsorHomePage();
        }
    },
    methods: {
        sponsorHomePage() {
            fetch(`${this.base}/sponsor/home`, {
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
                if (data.is_flagged == 1) {
                    this.alerting('Your account has been flagged. Please contact the admin for more information.');
                    setTimeout(() => {
                        this.logout();
                    }, 2000);
                }
                this.greetingText = `Welcome, ${data.name}`;
                this.profilePicSrc = `data:image/png;base64,${data.profile_pic}`;
                this.budgetText = `Budget: ${data.budget}₹`;
                this.spentText = `Spent: ${data.spent}₹`;
                this.subHeading1 = 'Active Campaigns';
                this.activeCampaigns = data.active_campaigns;
                this.subHeading2 = 'New Requests';
                this.newRequests = data.new_requests;
            })
            .catch(error => console.error(error));
        },
        campaignView(campaignId) {
            fetch(`${this.base}/sponsor/campaign/view/${campaignId}`, {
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
                this.modalType = "sponsorCampaignView";
                this.modalData = {
                    action: 'view',
                    campaignId: campaignId,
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
                };
                this.modalVisible = true;
            })
            .catch(error => console.error(error));
        },
        adView(campaignId, influencerId) {
            fetch(`${this.base}/sponsor/ad_request/view/${campaignId}/${influencerId}`, {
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
                this.modalType = "adView";
                this.modalData = {
                    name: data.name,
                    requirements: data.requirements,
                    payment_amount: data.payment_amount,
                    contact: data.contact,
                    isUpdated: data.influencer_updated,
                    campaignId: campaignId
                };
                this.influencerId = data.influencer_id;
                this.modalVisible = true;
            })
            .catch(error => console.error(error));
        },
        updateAd(campaignId, paymentAmount, requirements) {
            fetch(`${this.base}/sponsor/ad_request/view/${campaignId}/${this.influencerId}`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    payment_amount: paymentAmount,
                    requirements: requirements,
                    status: 'pending'
                })
            })
            .then(response => {
                if (response.ok) return response.json();
                else throw new Error(`Error ${response.status}`);
            })
            .then(() => {
                this.modalVisible = false;
                this.influencerId = -1;
                this.alerting('Ad Request Updated');
                this.sponsorHomePage();
            })
            .catch(error => console.error(error));
        },
        adAccept(campaignId, influencerId) {
            fetch(`${this.base}/sponsor/ad_request/view/${campaignId}/${influencerId}`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    payment_amount: '',
                    requirements: '',
                    status: 'accepted'
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.error_code) {
                    this.alerting(data.error_message);
                } else {
                    this.alerting('Ad Request Accepted');
                    this.sponsorHomePage();
                }
            })
            .catch(error => console.error(error));
        },
        adReject(campaignId, influencerId) {
            fetch(`${this.base}/sponsor/ad_request/view/${campaignId}/${influencerId}`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    payment_amount: '',
                    requirements: '',
                    status: 'rejected'
                })
            })
            .then(response => {
                if (response.ok) return response.json();
                else throw new Error(`Error ${response.status}`);
            })
            .then(() => {
                this.alerting('Ad Request Rejected');
                this.sponsorHomePage();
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
        logout() {
            fetch(`${this.base}/logout`, {
            method: 'GET',
            headers: {
                Authorization: `${this.sessionId}`
            }
            })
            .then(response => {
                if (response.ok) {
                this.$store.commit('removeSessionId');
                this.$router.push('/login');
                } else throw new Error(`Error ${response.status}`);
            })
            .catch(error => console.log(error));
        },
        close() {
            this.modalVisible = false;
        }
    }
};
</script>

<style scoped>
#profile-pic img {
    border: 3px solid #6a11cb;
}

.list-group-item {
    border-left: 4px solid #6a11cb !important;
    margin-bottom: 10px;
}

h4,
h5 {
    color: #4a4a4a;
}

#budget,
#spent {
    background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
    color: white;
    padding: 10px;
    border-radius: 5px;
    margin-top: 10px;
    margin-bottom: 10px;
}
</style>