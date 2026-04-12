<template>
    <div id="dashboard" class="container dashboard-container">
      <div class="row">
        <div class="col-12">
          <nav class="navbar navbar-expand-lg navbar-light py-2">
            <div class="container-fluid">
              <a id="heading" class="navbar-brand" href="#">Sponsor's Dashboard</a>
              <div id="navbar" class="navbar-nav ms-auto">
                <a
                  v-for="(link, index) in navLinks"
                  :key="index"
                  class="nav-link"
                  href="#"
                  @click.prevent="link.action"
                >
                  {{ link.name }}
                </a>
              </div>
            </div>
          </nav>
        </div>
      </div>

      <router-view/>

    </div>
</template>
  
<script>
  export default {
    name: 'Sponsor',
    data() {
      return {
        base: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001',
        navLinks: [
          { name: 'Home', action: () => this.$router.push('/sponsor/home') },
          { name: 'Campaigns', action: () => this.$router.push('/sponsor/campaigns') },
          { name: 'Find', action: () => this.$router.push('/sponsor/find') },
          { name: 'Stats', action: () => None },
          { name: 'Logout', action: this.logout }
        ],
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
        this.$router.push('/sponsor/home');
      }
    },
    methods: {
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
    }
  };
</script>
  
<style scoped>
.dashboard-container {
  background-color: white;
  border-radius: 10px;
  box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
  padding: 20px;
  margin-top: 20px;
}
.navbar {
  background-color: transparent !important;
}
.navbar-brand {
  color: #4a4a4a;
  font-weight: bold;
}
.nav-link {
  color: #4a4a4a;
}
</style>