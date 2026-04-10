<template>
  <div ref="root">
    <nav class="navbar navbar-expand-lg navbar-light fixed-top">
      <div class="container">
        <router-link class="navbar-brand" to="/">Influencia</router-link>
        <button
          class="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#navbarNav"
        >
          <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="navbarNav">
          <ul class="navbar-nav ms-auto">
            <li class="nav-item">
              <router-link class="nav-link" :to="{ path: '/', hash: '#features' }">Features</router-link>
            </li>
            <li class="nav-item">
              <router-link class="nav-link" :to="{ path: '/', hash: '#how-it-works' }">How It Works</router-link>
            </li>
            <li class="nav-item">
              <router-link class="btn btn-outline-primary me-2" to="/create_account">Sign Up</router-link>
            </li>
            <li class="nav-item">
              <router-link class="btn btn-primary" to="/login">Login</router-link>
            </li>
          </ul>
        </div>
      </div>
    </nav>

    <header class="hero">
      <div class="container text-center">
        <h1 class="mb-4">Connect. Collaborate. Succeed.</h1>
        <p class="lead mb-5">
          Influencia brings sponsors and influencers together for powerful partnerships.
        </p>
        <router-link to="/create_account" class="btn btn-light btn-lg me-3">Get Started</router-link>
        <a href="#learn-more" class="btn btn-outline-light btn-lg">Learn More</a>
      </div>
    </header>

    <section id="features" class="py-5 bg-light" ref="featuresSection">
      <div class="container">
        <h2 class="text-center mb-5">Why Choose Influencia?</h2>
        <div class="row">
          <div class="col-md-4 mb-4" v-for="(feature, index) in features" :key="index">
            <div class="text-center">
              <i :class="feature.icon + ' feature-icon mb-3'"></i>
              <h3>{{ feature.title }}</h3>
              <p>{{ feature.description }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="how-it-works" class="py-5 bg-light">
      <div class="container">
        <h2 class="text-center mb-5">How It Works</h2>
        <div class="row">
          <div class="col-md-6 mb-4">
            <h3>For Sponsors</h3>
            <ol>
              <li>Create your brand profile</li>
              <li>Set your campaign goals and budget</li>
              <li>Browse and connect with relevant influencers</li>
              <li>Collaborate and launch your campaign</li>
              <li>Track performance and optimize</li>
            </ol>
          </div>
          <div class="col-md-6 mb-4">
            <h3>For Influencers</h3>
            <ol>
              <li>Build your influencer profile</li>
              <li>Showcase your audience and engagement metrics</li>
              <li>Receive collaboration offers from brands</li>
              <li>Negotiate terms and execute campaigns</li>
              <li>Get paid and grow your influence</li>
            </ol>
          </div>
        </div>
      </div>
    </section>

    <section class="cta-section py-5">
      <div class="container text-center">
        <h2 class="mb-4">Ready to Elevate Your Influence?</h2>
        <p class="lead mb-4">Join thousands of successful partnerships on Influencia</p>
        <router-link to="/create_account" class="btn btn-primary btn-lg me-3">Sign Up Now</router-link>
        <a href="#contact" class="btn btn-outline-primary btn-lg">Contact Us</a>
      </div>
    </section>

    <footer class="footer py-4">
      <div class="container">
        <div class="row">
          <div class="col-md-6">
            <h5>Influencia</h5>
            <p>Connecting brands and influencers for impactful collaborations.</p>
          </div>
          <div class="col-md-3">
            <h5>Quick Links</h5>
            <ul class="list-unstyled">
              <li><a href="#about">About Us</a></li>
              <li><a href="#faq">FAQ</a></li>
              <li><a href="#privacy">Privacy Policy</a></li>
              <li><a href="#terms">Terms of Service</a></li>
            </ul>
          </div>
          <div class="col-md-3">
            <h5>Connect With Us</h5>
            <ul class="list-inline">
              <li class="list-inline-item"><a href="#"><i class="fab fa-facebook"></i></a></li>
              <li class="list-inline-item"><a href="#"><i class="fab fa-twitter"></i></a></li>
              <li class="list-inline-item"><a href="#"><i class="fab fa-instagram"></i></a></li>
              <li class="list-inline-item"><a href="#"><i class="fab fa-linkedin"></i></a></li>
            </ul>
          </div>
        </div>
        <hr />
        <div class="text-center">
          <p>&copy; 2024 Influencia. All rights reserved.</p>
        </div>
      </div>
    </footer>
  </div>
</template>

<script>
export default {
  name: 'Home',
  data() {
    return {
      features: [
        {
          icon: 'fas fa-handshake',
          title: 'Perfect Matches',
          description:
            'Our AI-powered algorithm ensures the best fit between sponsors and influencers.'
        },
        {
          icon: 'fas fa-chart-line',
          title: 'Real-time Analytics',
          description:
            'Track campaign performance and ROI with our comprehensive dashboard.'
        },
        {
          icon: 'fas fa-lock',
          title: 'Secure Transactions',
          description:
            'Our platform ensures safe and transparent financial transactions.'
        }
      ]
    };
  },
  methods: {
    scrollToSection(event) {
      event.preventDefault();
      const href = event.currentTarget.getAttribute('href');
      const target = this.$refs.root.querySelector(href);
      if (target) {
        const offsetTop = target.offsetTop;
        window.scroll({
          top: offsetTop,
          behavior: 'smooth'
        });
      }
    },
    handleScroll() {
      const features = this.$refs.featuresSection.querySelectorAll('.col-md-4');
      features.forEach(feature => {
        const featureTop = feature.getBoundingClientRect().top;
        if (featureTop < window.innerHeight - 100) {
          feature.style.opacity = 1;
          feature.style.transform = 'translateY(0)';
        }
      });
    }
  },
  mounted() {
    const anchors = this.$refs.root.querySelectorAll('a[href^="#"]');
    anchors.forEach(anchor => {
      anchor.addEventListener('click', this.scrollToSection);
    });

    const features = this.$refs.featuresSection.querySelectorAll('.col-md-4');
    features.forEach(feature => {
      feature.style.opacity = 0;
      feature.style.transform = 'translateY(20px)';
      feature.style.transition = 'opacity 0.5s, transform 0.5s';
    });

    window.addEventListener('scroll', this.handleScroll);
  },
  beforeUnmount() {
    window.removeEventListener('scroll', this.handleScroll);
  }
};
</script>

<style>
  body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background-color: #f8f9fa;
  }
  .navbar {
    background-color: #ffffff;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  }
  .navbar-brand {
    font-weight: bold;
    color: #4a4a4a;
  }
  .hero {
    background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
    color: white;
    padding: 100px 0;
  }
  .hero h1 {
    font-size: 3.5rem;
    font-weight: bold;
  }
  .feature-icon {
    font-size: 3rem;
    color: #6a11cb;
  }
  .cta-section {
    background-color: #f1f3f5;
  }
  .footer {
    background-color: #4a4a4a;
    color: white;
  }
</style>