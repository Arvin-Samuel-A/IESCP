<template>
    <div class="row mt-4">
        <div id="main-content" class="col-md-9">
            <button class="btn btn-success btn-sm" style="margin-right: 10px; margin-bottom: 10px;" @click="createCampaign()">Create A New Campaign</button>
            <button class="btn btn-success btn-sm" style="margin-bottom: 10px;" @click="downloadCampaigns()">Download Campaigns</button>
            <h5 id="sub-heading1" class="mb-3">Assigned Campaigns</h5>
            <div id="sub-content1" class="list-group mb-4">
                <!-- Active Campaigns -->
                <div v-for="(campaign, index) in assignedCampaigns" :key="'assigned-' + index"  :style="{border : campaign.is_flagged ? '2px solid red' : 'none'}"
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
            <h5 id="sub-heading2" class="mb-3">Unassigned Campaigns</h5>
            <div id="sub-content2" class="list-group">
                <!-- New Requests -->
                <div v-for="(campaign, index) in unassignedCampaigns" :key="'unassigned-' + index"  :style="{border : campaign.is_flagged ? '2px solid red' : 'none'}"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    Campaign: {{ campaign.id }} | {{ campaign.name }}
                    <div>
                        <button class="btn btn-warning btn-sm" style="margin: 2px;"
                            @click="campaignEdit(campaign.id)">Edit</button>
                        <button class="btn btn-danger btn-sm" style="margin: 2px;"
                            @click="campaignDelete(campaign.id)">Delete</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Modal 
    :visible="modalVisible"
    :modalType="modalType"
    :modalData="modalData"
    @sponsor-create-campaign="sponsorCreateCampaign"
    @sponsor-modify-campaign="sponsorModifyCampaign"
    @close="close"
    />
</template>

<script>
import Modal from '../Modal.vue';

export default {
    name: 'SponsorCampaigns',
    components: {
        Modal
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            assignedCampaigns: [],
            unassignedCampaigns: [],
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
            this.sponsorCampaignsPage();
        }
    },
    methods: {
        sponsorCampaignsPage() {
            fetch(`${this.base}/sponsor/campaign`, {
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
                    this.assignedCampaigns = data.assigned_campaigns;
                    this.unassignedCampaigns = data.unassigned_campaigns;
                })
                .catch(error => console.error(error));
        },
        createCampaign() {
            this.modalType = 'sponsorCampaignView';
            this.modalData = {
                action: 'create',
            };
            this.modalVisible = true;
        },
        sponsorCreateCampaign(data) {
            fetch(`${this.base}/sponsor/campaign/view/0`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            })
                .then(response => {
                    if (response.ok) {
                        this.modalVisible = false;
                        this.alerting('Campaign created successfully');
                        this.sponsorCampaignsPage();
                    } else throw new Error(`Error ${response.status}`);
                })
                .catch(error => console.error(error));
        },
        downloadCampaigns() {
            fetch(`${this.base}/sponsor/campaign/sheet`, {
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
                    this.alerting(data.message);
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
        campaignEdit(campaignId) {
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
                    action: 'modify',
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
        sponsorModifyCampaign(campaignId, data) {
            fetch(`${this.base}/sponsor/campaign/view/${campaignId}`, {
                method: 'POST',
                headers: {
                    Authorization: `${this.sessionId}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            })
                .then(response => {
                    if (response.ok) {
                        this.modalVisible = false;
                        this.alerting('Campaign modified successfully');
                        this.sponsorCampaignsPage();
                    } else throw new Error(`Error ${response.status}`);
                })
                .catch(error => console.error(error));
        },
        campaignDelete(campaignId) {
            fetch(`${this.base}/sponsor/campaign/view/${campaignId}`, {
                method: 'DELETE',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) {
                        this.alerting('Campaign deleted successfully');
                        this.sponsorCampaignsPage();
                    } else throw new Error(`Error ${response.status}`);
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
    border-left: 4px solid #6a11cb !important;
    margin-bottom: 10px;
}

h4,
h5 {
    color: #4a4a4a;
}
</style>