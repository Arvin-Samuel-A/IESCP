<template>
    <div v-if="visible" class="floatingParent">
        <div class="floating shadow">
            <button
            type="button"
            class="btn-close float-end"
            aria-label="Close"
            @click="this.$emit('close')"
            ></button>
            
            <div v-if="modalType === 'influencerCampaignView'">
                <h2>{{ modalData.name }}</h2>
                <p><strong>Sponsored by:</strong> {{ modalData.sponsor_name }}</p>
                <p><strong>Description:</strong> {{ modalData.description }}</p>
                <p><strong>Start Date:</strong> {{ modalData.start_date }}</p>
                <p><strong>End Date:</strong> {{ modalData.end_date }}</p>
                <p><strong>Goal:</strong> {{ modalData.goal }}</p>
                <p><strong>Contact:</strong> {{ modalData.contact }}</p>
            </div>
        
            <div v-else-if="modalType === 'updateCompletion'">
                <h2>Update Completion Percentage</h2>
                <input
                    type="range"
                    min="1"
                    max="100"
                    v-model="newCompletion"
                    class="slider"
                    @input="updateSlider()"
                    ref="completionSlider"
                />
                <p>Completion Percent: {{ newCompletion }}%</p>
                <button type="button" @click="updateCompletion(modalData.campaignId)">Update</button>
            </div>

            <div v-else-if="modalType === 'adView'">
                <h2>{{ modalData.name }}</h2>
                <p><strong>Requirements:</strong> <input ref="requirements" :value="modalData.requirements" required/></p>
                <p><strong>Payment Amount:</strong> <input ref="payment" type="number" :value="modalData.payment_amount" required></p>
                <p><strong>Contact:</strong> {{ modalData.contact }}</p>
                <p v-if="modalData.isUpdated"><strong>Updated</strong></p>
                <button type="button" @click="updateAd(modalData.campaignId)">Negotiate</button>
            </div>

            <div v-else-if="modalType === 'sponsorCampaignView'">
                <h2 v-if="modalData.action === 'modify'">Modify Campaign</h2>
                <h2 v-else-if="modalData.action === 'create'">Create Campaign</h2>
                <h2 v-else-if="modalData.action === 'view'">{{ modalData.name }}</h2>

                <p><strong>Name:</strong> <input ref="name" type="text" :value="modalData.name" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>Description:</strong> <input ref="description" type="text" :value="modalData.description" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>Budget:</strong> <input ref="budget" type="number" min="0" :value="modalData.budget" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>Start Date:</strong> <input ref="start_date" type="date" :value="modalData.start_date" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>End Date:</strong> <input ref="end_date" type="date" :value="modalData.end_date" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>Visibility:</strong> 
                    <select ref="visibility" :disabled="modalData.action === 'view'" required>
                        <option value="public" :selected="modalData.visibility === 'public'">Public</option>
                        <option value="private" :selected="modalData.visibility === 'private'">Private</option>
                    </select> 
                </p>
                <p><strong>Goal:</strong> <input ref="goal" type="text" :value="modalData.goal" :disabled="modalData.action === 'view'" required/></p>
                <p><strong>Assigned To:</strong> {{ modalData.assigned_to ?? 'None' }}</p>
                <p><strong>Payment Status:</strong> {{ modalData.payment_status }}</p>
                <p><strong>Contact:</strong> <input ref="contact" type="number" :value="modalData.contact" :disabled="modalData.action === 'view'" required/></p>

                <button v-if="modalData.action === 'create'" type="button" @click="sponsorCreateCampaign()">Create</button>
                <button v-if="modalData.action === 'modify'" type="button" @click="sponsorModifyCampaign(modalData.campaignId)">Modify</button>
            </div>

            <div v-else-if="modalType === 'influencerView'">
                <h2>{{ modalData.name }}</h2>
                <img :src="modalData.profile_pic" width="120" height="120" style="border-radius: 50%; margin-bottom: 20px;">
                <p v-if="modalData.industry"><strong>Industry:</strong> {{ modalData.industry }}</p>
                <p><strong>Followers:</strong> {{ modalData.followers_count }}</p>
                <p><strong>Ads Completed:</strong> {{ modalData.ads_completed }}</p>
                <p><strong>Instagram Id:</strong> {{ modalData.instagram_id }}</p>
                <p><strong>Contact:</strong> {{ modalData.contact }}</p>
            </div>

            <div v-else-if="modalType === 'selectCampaign'">
                <h2>Select Campaign</h2>
                <select ref="campaign" required>
                    <option v-for="campaign in modalData.campaigns" :value="campaign.id">{{ campaign.name }}</option>
                </select>
                <button type="button" @click="selectCampaign()">Select</button>
            </div>

            <div v-else-if="modalType === 'adminCampaignView'">
                <h2>{{ modalData.name }}</h2>
                <p><strong>Name:</strong> {{ modalData.name }}</p>
                <p><strong>Description:</strong> {{ modalData.description }}</p>
                <p><strong>Budget:</strong> {{ modalData.budget }}</p>
                <p><strong>Start Date:</strong> {{ modalData.start_date }}</p>
                <p><strong>End Date:</strong> {{ modalData.end_date }}</p>
                <p><strong>Visibility:</strong> {{ modalData.visibility }}</p>
                <p><strong>Goal:</strong> {{ modalData.goal }}</p>
                <p><strong>Assigned To:</strong> {{ modalData.assigned_to ?? 'None' }}</p>
                <p><strong>Payment Status:</strong> {{ modalData.payment_status }}</p>
                <p><strong>Contact:</strong> {{ modalData.contact }}</p>
            </div>

            <div v-else-if="modalType === 'sponsorView'">
                <h2>{{ modalData.name }}</h2>
                <img :src="modalData.profile_pic" width="120" height="120" style="border-radius: 50%; margin-bottom: 20px;">
                <p><strong>Industry:</strong> {{ modalData.industry }}</p>
                <p><strong>Budget:</strong> {{ modalData.budget }}</p>
                <p><strong>Spent:</strong> {{ modalData.spent }}</p>
                <p><strong>Contact:</strong> {{ modalData.contact }}</p>
            </div>

            <div v-else-if="modalType === 'addIndustry'">
                <h2>Add a New Industry</h2>
                <p><strong>Name:</strong> <input ref="industry" type="text" required></p>
                <button type="button" @click="addIndustry()">Add</button>
            </div>

            <div v-else-if="modalType === 'message'">
                <h2>Alert</h2>
                <p><strong>{{ modalData.message }}</strong></p>
            </div>
        </div>
    </div>
</template>

<script>
export default {
    name: 'Modal',
    props: {
        visible: {
            type: Boolean,
            required: true
        },
        modalType : {
            type: String,
            required: true
        },
        modalData : {
            type: Object,
            required: true
        }
    },
    data() {
        return {
            newCompletion: 0,
            threshold: 0,
        };
    },
    methods: {
        updateSlider() {
            if(this.newCompletion < this.threshold) {
                this.newCompletion = this.threshold;
            }
            this.updateSliderBackground();
        },
        updateSliderBackground() {
            const value = Math.round((this.newCompletion - 1) / (100 - 1) * 100);
            this.$refs.completionSlider.style.background = `linear-gradient(to right, #04AA6C ${value}%, #d3d3d2 ${value}%)`;
        },
        updateCompletion(campaignId) {
            this.$emit('update-completion', campaignId, this.newCompletion);
        },
        updateAd(campaignId) {
            this.$emit('update-ad', campaignId, this.$refs.payment.value, this.$refs.requirements.value);
        },
        sponsorCreateCampaign() {
            this.$emit('sponsor-create-campaign', {
                name: this.$refs.name.value,
                description: this.$refs.description.value,
                budget: this.$refs.budget.value,
                start_date: this.$refs.start_date.value,
                end_date: this.$refs.end_date.value,
                visibility: this.$refs.visibility.value,
                goal: this.$refs.goal.value,
                contact: this.$refs.contact.value
            });
        },
        sponsorModifyCampaign(campaignId) {
            this.$emit('sponsor-modify-campaign', campaignId, {
                name: this.$refs.name.value,
                description: this.$refs.description.value,
                budget: this.$refs.budget.value,
                start_date: this.$refs.start_date.value,
                end_date: this.$refs.end_date.value,
                visibility: this.$refs.visibility.value,
                goal: this.$refs.goal.value,
                contact: this.$refs.contact.value
            });
        },
        selectCampaign() {
            this.$emit('select-campaign', this.$refs.campaign.value);
        },
        addIndustry() {
            this.$emit('add-industry', this.$refs.industry.value);
        }
    },
    watch: {
        modalData() {
            if(this.modalType === 'updateCompletion') {
                this.threshold = this.modalData.currentCompletion;
                this.newCompletion = this.modalData.currentCompletion;
                this.$nextTick(() => {
                    this.updateSlider();
                });
            }
        }
    }
};
</script>

<style scoped>
.floatingParent {
    position: fixed;
    z-index: 1;
    left: 0;
    top: 0;
    width: 100%;
    height: 100%;
    background-color: rgba(0, 0, 0, 0.5);
    justify-content: center;
    align-items: center;
}

.floating {
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    z-index: 1000;
    width: 400px;
    background-color: #f8f9fb;
    border: 3px solid #6a11cb;
    padding: 15px;
    box-shadow: 0px 10px 30px 5px rgba(0, 0, 0, 0.3);
    border-radius: 20px;
}

.slider {
    appearance: none;
    width: 100%;
    height: 15px;
    border-radius: 5px;
    background: linear-gradient(to right, #04AA6C 0%, #04AA6C 50%, #d3d3d2 50%, #d3d3d2 100%);
    outline: none;
    opacity: 0.7;
    -webkit-transition: .2s;
    transition: opacity .2s;
}

.slider:hover {
    opacity: 1;
}

.slider::-webkit-slider-thumb {
    appearance: none;
    width: 25px;
    height: 25px;
    border-radius: 50%;
    background: #04AA6C;
    cursor: pointer;
    border: 2px solid #192822;
}

.slider::-moz-range-thumb {
    width: 25px;
    height: 25px;
    border-radius: 50%;
    background: #04AA6C;
    cursor: pointer;
}

</style>