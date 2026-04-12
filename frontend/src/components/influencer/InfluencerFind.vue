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
          v-for="(campaign, index) in searchResults"
          :key="'search-' + index"
          class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
        >
          <div>Campaign: {{ campaign.id }} | Company: {{ campaign.name }}</div>
          <div>
            <button class="btn btn-warning btn-sm" style="margin: 2px;" @click="campaignView(campaign.id)">View</button>
            <button class="btn btn-success btn-sm" style="margin: 2px;" @click="adApply(campaign.id)">Apply</button>
          </div>
        </div>
      </div>
  
      <Modal 
        :visible="modalVisible"
        :modalType="modalType"
        :modalData="modalData"
        @update-ad="apply"
        @close="close"
      />
</template>
  
<script>
import Modal from '../Modal.vue';

  export default {
    name: 'InfluencerFind',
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
        searchResults: []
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
        this.influencerFindPage();
      }
    },
    methods: {
      influencerFindPage() {
        fetch(`${this.base}/influencer/find/%`, {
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
            this.searchResults = data.campaigns;
          })
          .catch(error => console.log(error));
      },
      search() {
        fetch(`${this.base}/influencer/find/%${this.searchQuery}`, {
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
            this.searchResults = data.campaigns;
          })
          .catch(error => console.log(error));
      },
      campaignView(campaignId) {
        fetch(`${this.base}/influencer/campaign/view/${campaignId}`, {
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
            this.modalType = 'influencerCampaignView';
            this.modalData = {
              name : data.name,
              sponsor_name : data.sponsor_name,
              description : data.description,
              start_date : data.start_date,
              end_date : data.end_date,
              goal : data.goal,
              contact : data.contact,
            };
            this.modalVisible = true;
          })
          .catch(error => console.log(error));
      },
      adApply(campaignId) {
        fetch(`${this.base}/influencer/campaign/view/${campaignId}`, {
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
        fetch(`${this.base}/influencer/ad_request/view/${campaignId}`, {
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
            this.alerting('Ad Request Created');
            this.influencerFindPage();
          })
          .catch(error => console.log(error));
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
              sessionStorage.removeItem('sessionId');
              this.$router.push('/login');
            } else throw new Error(`Error ${response.status}`);
          })
          .catch(error => console.log(error));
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
      },
    },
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