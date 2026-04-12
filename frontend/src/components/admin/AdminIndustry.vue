<template>
    <div class="row mt-4">
        <div id="main-content" class="col-md-9">
            <button class="btn btn-success btn-sm" style="margin-right: 10px; margin-bottom: 10px;"
                @click="createIndustry()">Add a New Industry</button>
            <h5 id="sub-heading1" class="mb-3">Industries</h5>
            <div id="sub-content1" class="list-group mb-4">
                <div v-for="(industry, index) in industries" :key="'industry-' + index"
                    class="list-group-item list-group-item-action d-flex justify-content-between align-items-center">
                    Industry: {{ industry.id }} | {{ industry.name[0].toUpperCase() + industry.name.substring(1) }}
                    <div>
                        <button class="btn btn-danger btn-sm" style="margin: 2px;"
                            @click="industryDelete(industry.id)">Delete</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Modal 
        :visible="modalVisible" 
        :modalType="modalType" 
        :modalData="modalData"
        @add-industry="addIndustry"
        @close="close" 
    />
</template>

<script>
import Modal from '../Modal.vue';

export default {
    name: 'AdminIndustry',
    components: {
        Modal
    },
    data() {
        return {
            base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
            industries: [],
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
            this.adminIndustryPage();
        }
    },
    methods: {
        adminIndustryPage() {
            fetch(`${this.base}/industries`, {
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
                    this.industries = data.industries;
                })
                .catch(error => console.error(error));
        },
        createIndustry() {
            this.modalType = 'addIndustry';
            this.modalVisible = true;
        },
        addIndustry(industry) {
            fetch(`${this.base}/admin/industry/0`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `${this.sessionId}`
                },
                body: JSON.stringify({
                    name: industry,
                })
            })
                .then(response => {
                    if (response.ok) {
                        this.modalVisible = false;
                        this.alerting("Industry added successfully");
                        this.adminIndustryPage();
                    } else throw new Error(`Error ${response.status}`);
                })
                .catch(error => console.error(error));
        },
        industryDelete(industryId) {
            fetch(`${this.base}/admin/industry/${industryId}`, {
                method: 'DELETE',
                headers: {
                    Authorization: `${this.sessionId}`
                }
            })
                .then(response => {
                    if (response.ok) {
                        this.alerting("Industry deleted successfully");
                        this.adminIndustryPage();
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
    border-left: 4px solid #6a11cb;
    margin-bottom: 10px;
}

h4,
h5 {
    color: #4a4a4a;
}
</style>