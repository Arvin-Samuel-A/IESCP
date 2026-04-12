<template>
    <div>
      <div class="login-page">
        <router-link to="/" class="back-to-home">
          <i class="fas fa-arrow-left me-2"></i>Back to Home
        </router-link>
        <div class="login-container">
          <div class="login-logo">
            <h1>Influencia</h1>
          </div>
          <form @submit.prevent="login">
            <div class="form-floating mb-3">
              <input
                type="text"
                class="form-control"
                id="username"
                placeholder="Username"
                v-model="username"
                required
              />
              <label for="username">Username</label>
            </div>
            <div class="form-floating mb-3">
              <input
                type="password"
                class="form-control"
                id="password"
                placeholder="Password"
                v-model="password"
                required
              />
              <label for="password">Password</label>
            </div>
            <button type="submit" class="btn btn-login w-100">Log In</button>
          </form>
          <div class="forgot-password">
            <a href="#">Forgot password?</a>
          </div>
        </div>
      </div>
    </div>
</template>
  
<script>
  export default {
    name: 'Login',
    data() {
      return {
        base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
        username: '',
        password: ''
      };
    },
    methods: {
      login() {
        fetch(`${this.base}/login`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            username: this.username,
            password: this.password
          })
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
            } else if (data.role === 'admin') {
              this.$router.push('/admin');
            }
          })
          .catch(error => {
            console.log(error);
          });
      }
    }
  };
</script>
  
<style scoped>
  .login-page {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 100vh;
    position: relative;
  }
  .login-container {
    background-color: white;
    border-radius: 10px;
    padding: 40px;
    box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
    max-width: 400px;
    width: 100%;
    margin: auto;
  }
  .login-logo {
    text-align: center;
    margin-bottom: 30px;
  }
  .form-floating {
    margin-bottom: 20px;
  }
  .btn-login {
    background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
    border: none;
    color: white;
    font-weight: bold;
    padding: 10px 0;
  }
  .btn-login:hover {
    opacity: 0.9;
  }
  .forgot-password {
    text-align: center;
    margin-top: 15px;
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
</style>