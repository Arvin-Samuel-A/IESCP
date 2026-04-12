<template>
    <div class="input-group" style="width: 400px; margin: 20px auto; text-align: center;">
        <input
          type="text"
          class="form-control"
          placeholder="Search"
          v-model="searchQuery"
          style="width: 280px;"
        />
        <button class="btn btn-outline-secondary" type="button" @click="search">Search</button>
    </div>
    <div class="list-group mb-4">
        <div
          v-for="(influencer, index) in searchResults"
          :key="'search-' + index"
          class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
        >
          <div>Influencer: {{ influencer.id }} | Name: {{ influencer.name }}</div>
          <div>
            <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="influencerView(influencer.id)">View</button>
            <button class="btn btn-success btn-sm" style="margin: 2px;" @click="selectCampaign(influencer.id)">Request</button>
          </div>
        </div>
      </div>
  
      <Modal 
        :visible="modalVisible"
        :modalType="modalType"
        :modalData="modalData"
        @select-campaign="adApply"
        @update-ad="apply"
        @close="close"
      />
</template>
<script>
import Modal from '../Modal.vue';

export default {
    name: 'SponsorFind',
    components: {
        Modal
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            modalVisible: false,
            modalType: '',
            modalData: {},
            searchQuery: '',
            searchResults: [],
            influencerId: -1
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
            this.sponsorFindPage();
        }
    },
    methods: {
        sponsorFindPage() {
            fetch(`${this.base}/sponsor/influencer/%`, {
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
                    this.searchResults = data.influencers;
                })
                .catch(error => console.error(error));
        },
        search() {
            fetch(`${this.base}/sponsor/influencer/%${this.searchQuery}`, {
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
                    this.searchResults = data.influencers;
                })
                .catch(error => console.error(error));
        },
        influencerView(influencerId) {
            fetch(`${this.base}/sponsor/influencer/view/${influencerId}`, {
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
                        followers_count: data.followers_count,
                        ads_completed: data.ads_completed,
                        instagram_id: data.instagram_id,
                        contact: data.contact
                    };
                    this.modalVisible = true;
                })
                .catch(error => console.error(error));
        },
        selectCampaign(influencerId) {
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
                    this.modalType = 'selectCampaign';
                    this.modalData = {
                        campaigns: data.unassigned_campaigns,
                    };
                    this.influencerId = influencerId;
                    this.modalVisible = true;
                })
                .catch(error => console.error(error));
        },
        adApply(campaignId) {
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
                this.modalType = 'adView';  
                this.modalData = {
                    name: data.name,
                    requirements: data.requirements,
                    payment_amount: data.payment_amount,
                    contact: data.contact,
                    campaignId: campaignId
                }
                this.modalVisible = true;
            })
            .catch(error => console.log(error));
        },
        apply(campaignId, paymentAmount, requirements) {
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
                    this.sponsorFindPage();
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