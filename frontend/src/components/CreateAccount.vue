<template>
    <div>
        <router-link to="/" class="back-to-home">
        <i class="fas fa-arrow-left me-2"></i>Back to Home
        </router-link>
        <div class="signup-container">
        <div class="signup-logo">
            <h1>Influencia</h1>
        </div>
        <form id="signupForm" enctype="multipart/form-data" @submit.prevent="submitForm">
            <div class="toggle-container">
            <div class="btn-group" role="group" aria-label="User Type Toggle">
                <input
                type="radio"
                class="btn-check"
                name="role"
                id="influencerToggle"
                value="influencer"
                autocomplete="off"
                v-model="role"
                @change="updateFields"
                checked
                />
                <label class="btn btn-outline-primary" for="influencerToggle">Influencer</label>
                <input
                type="radio"
                class="btn-check"
                name="role"
                id="sponsorToggle"
                value="sponsor"
                autocomplete="off"
                v-model="role"
                @change="updateFields"
                />
                <label class="btn btn-outline-primary" for="sponsorToggle">Sponsor</label>
            </div>
            </div>
            <div class="form-floating mb-3">
            <input
                type="text"
                class="form-control"
                id="username"
                name="username"
                placeholder="Username"
                v-model="form.username"
                required
            />
            <label for="username">Username</label>
            </div>
            <div class="form-floating mb-3">
            <input
                type="password"
                class="form-control"
                id="password"
                name="password"
                placeholder="Password"
                v-model="form.password"
                required
            />
            <label for="password">Password</label>
            </div>
            <div class="form-floating mb-3">
            <input
                type="text"
                class="form-control"
                id="name"
                name="name"
                placeholder="Name"
                v-model="form.name"
                required
            />
            <label for="name">Name</label>
            </div>
            <div class="mb-3">
            <label for="profileImage" class="form-label">Profile Image</label>
            <input
                type="file"
                class="form-control"
                id="profileImage"
                name="image"
                @change="handleFileUpload"
                required
            />
            </div>
            <div class="form-floating mb-3">
            <input
                type="tel"
                class="form-control"
                id="contact"
                name="contact"
                placeholder="Contact"
                v-model="form.contact"
                required
            />
            <label for="contact">Contact</label>
            </div>
            <div class="form-floating mb-3">
              <input
                  type="email"
                  class="form-control"
                  id="email"
                  name="email"
                  placeholder="Email"
                  v-model="form.email"
                  required
              />
              <label for="email">E-mail</label>
              </div>
            <div class="form-floating mb-3">
            <select
                class="form-select"
                id="industry"
                name="industry"
                v-model="form.industry"
                required
            >
                <option value="" disabled>Select an industry</option>
                <option
                v-for="industry in industries"
                :key="industry.id"
                :value="industry.id"
                >
                {{ industry.name.charAt(0).toUpperCase() + industry.name.slice(1) }}
                </option>
            </select>
            <label for="industry">Industry</label>
            </div>

            <!-- Dynamic Fields -->
            <div v-if="role === 'influencer'">
            <div class="form-floating mb-3">
                <input
                type="number"
                class="form-control"
                id="followersCount"
                name="followers_count"
                placeholder="Followers Count"
                v-model="form.followers_count"
                required
                />
                <label for="followersCount">Followers Count</label>
            </div>
            <div class="form-floating mb-3">
                <input
                type="text"
                class="form-control"
                id="upiId"
                name="upi_id"
                placeholder="UPI ID"
                v-model="form.upi_id"
                required
                />
                <label for="upiId">UPI ID</label>
            </div>
            <div class="form-floating mb-3">
                <input
                type="text"
                class="form-control"
                id="instagramId"
                name="instagram_id"
                placeholder="Instagram ID"
                v-model="form.instagram_id"
                required
                />
                <label for="instagramId">Instagram ID</label>
            </div>
            </div>
            <div v-else-if="role === 'sponsor'">
            <div class="form-floating mb-3">
                <input
                type="number"
                class="form-control"
                id="budget"
                name="budget"
                placeholder="Budget"
                v-model="form.budget"
                required
                />
                <label for="budget">Budget</label>
            </div>
            </div>

            <button type="submit" class="btn btn-signup w-100">Sign Up</button>
        </form>
        </div>
    </div>
</template>
  
<script>
  export default {
    name: 'CreateAccount',
    data() {
      return {
        base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
        role: 'influencer',
        form: {
          username: '',
          password: '',
          name: '',
          image: null,
          contact: '',
          email: '',
          industry: '',
          // Influencer fields
          followers_count: null,
          upi_id: '',
          instagram_id: '',
          // Sponsor fields
          budget: null
        },
        industries: []
      };
    },
    mounted() {
      this.fetchIndustries();
    },
    methods: {
      fetchIndustries() {
        fetch(`${this.base}/industries`)
          .then(response => response.json())
          .then(data => {
            this.industries = data.industries;
          })
          .catch(error => console.error(error));
      },
      updateFields() {
        if (this.role === 'influencer') {
          this.form.budget = null;
        } else if (this.role === 'sponsor') {
          this.form.followers_count = null;
          this.form.upi_id = '';
          this.form.instagram_id = '';
        }
      },
      handleFileUpload(event) {
        this.form.image = event.target.files[0];
      },
      submitForm() {
        const formData = new FormData();
        formData.append('role', this.role);
        formData.append('username', this.form.username);
        formData.append('password', this.form.password);
        formData.append('name', this.form.name);
        formData.append('contact', this.form.contact);
        formData.append('email', this.form.email);
        formData.append('industry', this.form.industry);
        formData.append('image', this.form.image);
  
        if (this.role === 'influencer') {
          formData.append('followers_count', this.form.followers_count);
          formData.append('upi_id', this.form.upi_id);
          formData.append('instagram_id', this.form.instagram_id);
        } else if (this.role === 'sponsor') {
          formData.append('budget', this.form.budget);
        }
  
        fetch(`${this.base}/create_account`, {
          method: 'POST',
          body: formData
        })
          .then(response => {
            if (response.ok) return response.json();
            else throw new Error(`Error ${response.status}`);
          })
          .then(data => {
            this.$store.commit('setSessionId', data.session_id);
            if (data.role === 'sponsor') {
              this.$router.push('/sponsor');
            } else if (data.role === 'influencer') {
              this.$router.push('/influencer');
            }
          })
          .catch(error => console.error(error));
      }
    }
  };
</script>
  
<style scoped>
  .signup-container {
    background-color: white;
    border-radius: 10px;
    padding: 40px;
    box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
    margin: auto;
    max-width: 500px;
    width: 100%;
  }
  .signup-logo {
    text-align: center;
    margin-bottom: 30px;
  }
  .form-floating {
    margin-bottom: 20px;
  }
  .btn-signup {
    background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
    border: none;
    color: white;
    font-weight: bold;
    padding: 10px 0;
  }
  .btn-signup:hover {
    opacity: 0.9;
  }
  .back-to-home {
    position: absolute;
    top: 20px;
    left: 20px;
    color: white;
    text-decoration: none;
  }
  .back-to-home:hover {
    text-decoration: underline;
  }
  .toggle-container {
    display: flex;
    justify-content: center;
    margin-bottom: 20px;
  }
</style>