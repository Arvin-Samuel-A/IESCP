import { createStore } from 'vuex';

const store = createStore({
    state() {
        return {
            sessionId : null,
        }
    },
    mutations: {
        setSessionId(state, sessionId) {
            state.sessionId = sessionId;
        },
        removeSessionId(state) {
            state.sessionId = null;
        }
    },
    getters : {
        getSessionId(state) {
            return state.sessionId;
        }
    },
});

export default store;