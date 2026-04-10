import { createRouter, createWebHistory } from 'vue-router';
import Home from './components/Home.vue'
import Login from './components/Login.vue';
import CreateAccount from './components/CreateAccount.vue';

import Admin from './components/admin/Admin.vue';
import AdminHome from './components/admin/AdminHome.vue';
import AdminFind from './components/admin/AdminFind.vue';
import AdminIndustry from './components/admin/AdminIndustry.vue';

import Influencer from './components/influencer/Influencer.vue';
import InfluencerHome from './components/influencer/InfluencerHome.vue';
import InfluencerFind from './components/influencer/InfluencerFind.vue';

import Sponsor from './components/sponsor/Sponsor.vue';
import SponsorHome from './components/sponsor/SponsorHome.vue';
import SponsorCampaigns from './components/sponsor/SponsorCampaigns.vue';
import SponsorFind from './components/sponsor/SponsorFind.vue';

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/create_account',
    name: 'CreateAccount',
    component: CreateAccount
  },
  {
    path: '/admin',
    name: 'Admin',
    component: Admin,
    children : [
        { 
          path: 'home',
          name: 'AdminHome',
          component: AdminHome
        },
        {
          path: 'find',
          name: 'AdminFind',
          component: AdminFind
        },
        {
          path: 'industry',
          name: 'AdminIndustry',
          component: AdminIndustry
        }
    ]
  },
  {
    path: '/influencer',
    name: 'Influencer',
    component: Influencer,
    children : [
        {
            path: 'home',
            name: 'InfluencerHome',
            component: InfluencerHome
        },
        {
            path: 'find',
            name: 'InfluencerFind',
            component: InfluencerFind
        }
    ]
  },
  {
    path: '/sponsor',
    name: 'Sponsor',
    component: Sponsor,
    children : [
      {
          path: 'home',
          name: 'SponsorHome',
          component: SponsorHome
      },
      {
          path: 'campaigns',
          name: 'SponsorCampaigns',
          component: SponsorCampaigns
      },
      {
          path: 'find',
          name: 'SponsorFind',
          component: SponsorFind
      }
  ]
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

export default router;