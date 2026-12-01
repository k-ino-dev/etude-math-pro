// MathsProf SPA Router & Orchestrator — 2026 SaaS Commercial Edition
const app = {
  mainContainer: null,
  appShell: null,
  loginContainer: null,

  init() {
    this.mainContainer = document.getElementById('main-view');
    this.appShell = document.getElementById('app');
    this.loginContainer = document.getElementById('login-container');

    // Initialize Global Components
    Toast.init();
    Modal.init();
    Navbar.init();
    Sidebar.init();

    // Listen to hash changes
    window.addEventListener('hashchange', () => this.handleRoute());

    // Multi-Device Auto-Sync: Refresh state when tab is focused or becomes visible
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible' && API.isAuthenticated()) {
        State.loadInitialData();
      }
    });

    window.addEventListener('focus', () => {
      if (API.isAuthenticated()) {
        State.loadInitialData();
      }
    });

    // Periodic background sync every 30 seconds when active
    setInterval(() => {
      if (document.visibilityState === 'visible' && API.isAuthenticated()) {
        State.loadInitialData();
      }
    }, 30000);

    // Initial routing
    this.handleRoute();
  },

  async handleRoute() {
    const hash = window.location.hash || '#dashboard';
    const isAuth = API.isAuthenticated();

    if (!isAuth && hash !== '#login') {
      this.showLogin();
      return;
    }

    if (isAuth && hash === '#login') {
      window.location.hash = '#dashboard';
      return;
    }

    if (isAuth) {
      this.showApp();
      // Ensure initial state is loaded
      if (!State.user) {
        await State.loadInitialData();
      }
    }

    Sidebar.setActiveRoute(hash);

    if (this.mainContainer) {
      this.mainContainer.id = 'main-view';
    }

    // Route dispatch
    if (hash === '#login') {
      this.showLogin();
    } else if (hash === '#dashboard' || hash === '' || hash === '#') {
      DashboardView.render(this.mainContainer);
    } else if (hash.startsWith('#students/')) {
      const studentId = parseInt(hash.replace('#students/', ''));
      StudentDetailView.render(this.mainContainer, studentId);
    } else if (hash === '#students') {
      StudentsView.render(this.mainContainer);
    } else if (hash === '#groups') {
      GroupsView.render(this.mainContainer);
    } else if (hash === '#planning') {
      PlanningView.render(this.mainContainer);
    } else if (hash === '#timetable') {
      TimetableView.render(this.mainContainer);
    } else if (hash.startsWith('#attendance')) {
      const sessionId = hash.includes('/') ? hash.split('/')[1] : null;
      AttendanceView.render(this.mainContainer, sessionId);
    } else if (hash === '#payments') {
      PaymentsView.render(this.mainContainer);
    } else if (hash.startsWith('#settings')) {
      SettingsView.render(this.mainContainer);
    } else {
      DashboardView.render(this.mainContainer);
    }

    window.scrollTo(0, 0);
  },

  showToast(message, type = 'info') {
    if (type === 'success') Toast.success(message);
    else if (type === 'error') Toast.error(message);
    else if (type === 'warning') Toast.warning(message);
    else Toast.info(message);
  },

  showLogin() {
    this.appShell.classList.add('hidden');
    this.loginContainer.classList.remove('hidden');
    LoginView.render(this.loginContainer);
  },

  showApp() {
    this.loginContainer.classList.add('hidden');
    this.appShell.classList.remove('hidden');
  },

  logout() {
    API.setToken(null);
    API.setUser(null);
    State.user = null;
    Toast.info(I18n.currentLang === 'ar' ? 'تم تسجيل الخروج بنجاح.' : 'Vous êtes déconnecté.');
    window.location.hash = '#login';
  },

  navigate(route) {
    window.location.hash = route;
  },

  // Modal shortcuts
  openNewStudentModal() {
    StudentsView.openModal();
  },

  openNewGroupModal() {
    GroupsView.openModal();
  },

  openQuickActionMenu() {
    const quickMenu = document.getElementById('quick-action-menu');
    if (quickMenu) {
      quickMenu.classList.toggle('hidden');
    } else {
      this.openNewSessionModal();
    }
  },

  async openNewSessionModal(defaultDate = null, defaultDayIdx = null) {
    if (window.PlanningView && PlanningView.openSchedulerModal) {
      let dateStr = defaultDate;
      if (!dateStr && defaultDayIdx !== null && defaultDayIdx !== undefined) {
        const now = new Date();
        const curDay = now.getDay();
        const diffToMon = (curDay === 0 ? -6 : 1) - curDay;
        const target = new Date(now);
        target.setDate(now.getDate() + diffToMon + defaultDayIdx);
        dateStr = PlanningView.formatLocalDate(target);
      }
      PlanningView.openSchedulerModal(dateStr, null);
    } else {
      window.location.hash = '#planning';
    }
  },

  openNewPaymentModal(preSelectedStudentId = null) {
    PaymentsView.openModal(preSelectedStudentId);
  }
};

// Auto-initialize application when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => app.init());
} else {
  app.init();
}
