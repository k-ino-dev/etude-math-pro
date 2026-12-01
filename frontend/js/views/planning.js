// Planning View — Recurring Weekly Planning + Punctual Exceptions (Étude Math Pro)
const PlanningView = {
  viewMode: 'week', // 'week' (7-day columns), 'grid' (Timetable 08:00-22:00), 'list'
  currentDate: new Date(),
  sessions: [],
  minHour: 8,  // 08:00
  maxHour: 22, // 22:00

  formatLocalDate(d) {
    const yyyy = d.getFullYear();
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    return `${yyyy}-${mm}-${dd}`;
  },

  async render(container) {
    const isAr = I18n.currentLang === 'ar';

    container.innerHTML = `
      <div class="space-y-6 animate-fade-in max-w-7xl mx-auto">
        
        <!-- Header & Action Bar -->
        <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 class="text-xl sm:text-2xl font-black text-slate-900 tracking-tight flex items-center gap-2.5">
              <div class="w-9 h-9 rounded-2xl bg-[#fdfaf3] border border-[#ebd9b5] text-[#a27e38] flex items-center justify-center font-bold shadow-xs">
                <i data-lucide="calendar-clock" class="w-5 h-5"></i>
              </div>
              <span>${isAr ? 'جدول الأوقات والحصص' : 'Planning & Séances Récurrentes'}</span>
            </h1>
            <p class="text-xs sm:text-sm text-slate-500 mt-1">
              ${isAr 
                ? 'برمجة أسبوعية تلقائية مع إمكانية تعديل حصة واحدة استثنائياً أو السلسلة كاملة.' 
                : 'Planification hebdomadaire récurrente avec gestion des exceptions ponctuelles et conflits.'}
            </p>
          </div>

          <div class="flex flex-wrap items-center gap-2.5">
            <!-- View Mode Switcher -->
            <div class="flex bg-[#eee7db] p-1 rounded-2xl border border-[#ded5c5] text-xs font-bold text-slate-700">
              <button onclick="PlanningView.setViewMode('week')" id="plan-btn-week" class="px-3 py-1.5 rounded-xl transition-all ${this.viewMode === 'week' ? 'bg-white text-slate-900 shadow-xs' : 'hover:text-slate-900'}">${isAr ? 'الأسبوع (أعمدة)' : 'Semaine'}</button>
              <button onclick="PlanningView.setViewMode('grid')" id="plan-btn-grid" class="px-3 py-1.5 rounded-xl transition-all ${this.viewMode === 'grid' ? 'bg-white text-slate-900 shadow-xs' : 'hover:text-slate-900'}">${isAr ? 'جدول الساعات' : 'Grille Horaires'}</button>
              <button onclick="PlanningView.setViewMode('list')" id="plan-btn-list" class="px-3 py-1.5 rounded-xl transition-all ${this.viewMode === 'list' ? 'bg-white text-slate-900 shadow-xs' : 'hover:text-slate-900'}">${I18n.t('list_view')}</button>
            </div>

            <!-- Link to Timetable -->
            <a href="#timetable" class="px-3.5 py-2.5 bg-white hover:bg-[#fbf9f4] text-slate-700 border border-[#ded7ca] text-xs sm:text-sm font-bold rounded-2xl shadow-xs transition-all flex items-center gap-1.5 hidden sm:inline-flex">
              <i data-lucide="layout-grid" class="w-4 h-4 text-[#a27e38]"></i>
              <span>${isAr ? 'جدول الأوقات' : 'Emploi du Temps'}</span>
            </a>

            <!-- Download Tomorrow's PDF -->
            <a href="/api/reports/daily/tomorrow/pdf" target="_blank" class="px-3.5 py-2.5 bg-white hover:bg-[#fbf9f4] text-slate-700 border border-[#ded7ca] text-xs sm:text-sm font-bold rounded-2xl shadow-xs transition-all flex items-center gap-1.5 hidden md:inline-flex">
              <i data-lucide="file-text" class="w-4 h-4 text-[#a27e38]"></i>
              <span>PDF Demain</span>
            </a>

            <!-- Add Session Button -->
            ${State.isAdmin() ? `
            <button onclick="PlanningView.openSchedulerModal()" class="px-4 py-2.5 btn-gold-action text-xs sm:text-sm font-black flex items-center gap-2">
              <i data-lucide="plus" class="w-4 h-4"></i>
              <span>${isAr ? 'إضافة حصة' : 'Ajouter une séance'}</span>
            </button>
            ` : ''}
          </div>
        </div>

        <!-- Navigation Bar -->
        <div class="bg-white p-4 rounded-3xl border border-[#ede7db] shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <button onclick="PlanningView.navigateDate(-1)" class="p-2 text-slate-600 hover:text-slate-900 hover:bg-[#ede5d8] rounded-xl transition-colors" title="Semaine précédente">
              <i data-lucide="chevron-left" class="w-5 h-5 rtl:rotate-180"></i>
            </button>
            <button onclick="PlanningView.today()" class="px-3.5 py-1.5 text-xs font-bold text-slate-800 bg-[#f4eee3] hover:bg-[#ede5d8] rounded-xl transition-colors border border-[#ded5c5]">
              ${I18n.t('today')}
            </button>
            <button onclick="PlanningView.navigateDate(1)" class="p-2 text-slate-600 hover:text-slate-900 hover:bg-[#ede5d8] rounded-xl transition-colors" title="Semaine suivante">
              <i data-lucide="chevron-right" class="w-5 h-5 rtl:rotate-180"></i>
            </button>
          </div>

          <h3 class="text-sm sm:text-base font-black text-slate-900 capitalize text-center" id="plan-period-label">
            ${isAr ? 'الأسبوع الحالي' : 'Semaine en cours'}
          </h3>

          <div class="flex items-center justify-center sm:justify-end gap-3 text-xs font-semibold text-slate-500 flex-wrap">
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-[#c5a059]"></span> ${isAr ? 'أسبوعية قارة' : 'Récurrente'}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-indigo-500"></span> ${isAr ? 'استثناء' : 'Exception'}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-emerald-500"></span> ${isAr ? 'تم تسجيل الحضور' : 'Appel fait'}</span>
          </div>
        </div>

        <!-- Timetable Content Container -->
        <div id="calendar-content" class="bg-white rounded-3xl p-3 sm:p-5 border border-[#ede7db] shadow-xs min-h-[520px] overflow-hidden">
          <!-- Injected dynamically -->
        </div>

      </div>
    `;

    if (window.lucide) lucide.createIcons();
    await this.loadSessions();
  },

  setViewMode(mode) {
    this.viewMode = mode;
    ['week', 'grid', 'list'].forEach(m => {
      const btn = document.getElementById(`plan-btn-${m}`);
      if (btn) {
        btn.className = `px-3 py-1.5 rounded-xl transition-all ${this.viewMode === m ? 'bg-white text-slate-900 shadow-xs' : 'hover:text-slate-900'}`;
      }
    });
    this.renderCalendar();
  },

  navigateDate(delta) {
    this.currentDate.setDate(this.currentDate.getDate() + (delta * 7));
    this.loadSessions();
  },

  today() {
    this.currentDate = new Date();
    this.loadSessions();
  },

  async loadSessions() {
    try {
      const weekDates = this.getWeekDates();
      const startStr = this.formatLocalDate(weekDates[0]);
      const endStr = this.formatLocalDate(weekDates[6]);
      this.sessions = await API.get(`/api/sessions?start_date=${startStr}&end_date=${endStr}`);
      State.sessions = this.sessions;
      this.renderCalendar();
    } catch (e) {
      console.error(e);
      Toast.error('Erreur lors du chargement des séances.');
    }
  },

  getWeekDates() {
    const curr = new Date(this.currentDate);
    const day = curr.getDay();
    const diffToMonday = (day === 0 ? -6 : 1) - day;
    const monday = new Date(curr);
    monday.setDate(curr.getDate() + diffToMonday);
    monday.setHours(0, 0, 0, 0);

    const weekDays = [];
    for (let i = 0; i < 7; i++) {
      const d = new Date(monday);
      d.setDate(monday.getDate() + i);
      weekDays.push(d);
    }
    return weekDays;
  },

  renderCalendar() {
    const calContent = document.getElementById('calendar-content');
    const periodLabel = document.getElementById('plan-period-label');
    if (!calContent) return;

    if (this.viewMode === 'week') {
      this.renderWeekView(calContent, periodLabel);
    } else if (this.viewMode === 'grid') {
      this.renderTimetableGrid(calContent, periodLabel);
    } else {
      this.renderListView(calContent, periodLabel);
    }

    if (window.lucide) lucide.createIcons();
  },

  getSessionBadgeHtml(s, isAr) {
    if (s.has_conflict) {
      return `<span class="text-[9px] font-bold px-1.5 py-0.2 rounded-md bg-rose-100 text-rose-700" title="${s.conflict_details || ''}">⚠️ ${isAr ? 'تعارض' : 'Conflit'}</span>`;
    }
    if (s.is_exception) {
      return `<span class="text-[9px] font-bold px-1.5 py-0.2 rounded-md bg-indigo-100 text-indigo-700">⚡ ${isAr ? 'استثناء' : 'Exception'}</span>`;
    }
    if (s.is_recurring) {
      return `<span class="text-[9px] font-bold px-1.5 py-0.2 rounded-md bg-[#f4eee3] text-[#856428] border border-[#ebd9b5]">🔁 ${isAr ? 'قارة' : 'Hebdo'}</span>`;
    }
    return `<span class="text-[9px] font-bold px-1.5 py-0.2 rounded-md bg-slate-100 text-slate-600">📅 ${isAr ? 'مرة واحدة' : 'Ponctuelle'}</span>`;
  },

  // --- 1. 7-DAY WEEK VIEW ---
  renderWeekView(container, labelEl) {
    const weekDays = this.getWeekDates();
    const locale = I18n.currentLang === 'ar' ? 'ar-TN' : 'fr-FR';
    const isAr = I18n.currentLang === 'ar';

    if (labelEl) {
      const opt = { day: 'numeric', month: 'short' };
      labelEl.innerText = `${weekDays[0].toLocaleDateString(locale, opt)} — ${weekDays[6].toLocaleDateString(locale, { ...opt, year: 'numeric' })}`;
    }

    const dayNamesFr = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI', 'DIMANCHE'];
    const dayNamesAr = ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
    const dayNames = isAr ? dayNamesAr : dayNamesFr;
    const todayStr = this.formatLocalDate(new Date());

    container.innerHTML = `
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-7 gap-3.5">
        ${weekDays.map((dateObj, idx) => {
          const dateStr = this.formatLocalDate(dateObj);
          const isToday = (todayStr === dateStr);
          const daySessions = (this.sessions || [])
            .map((s, globalIdx) => ({ ...s, _idx: globalIdx }))
            .filter(s => s.date === dateStr)
            .sort((a, b) => (a.start_time || '').localeCompare(b.start_time || ''));

          return `
            <div class="rounded-3xl p-3 sm:p-3.5 border transition-all flex flex-col min-h-[340px] ${
              isToday 
                ? 'bg-gradient-to-b from-[#fdfbf6] to-[#f8f2e4] border-[#d8c29d] shadow-sm ring-2 ring-[#c5a059]/30' 
                : 'bg-[#faf8f5] border-[#ede7db] hover:border-[#dfd3c0]'
            }">
              
              <!-- Column Day Header -->
              <div class="pb-2.5 mb-3 border-b ${isToday ? 'border-[#ebd9b5]' : 'border-[#ede7db]'} flex items-center justify-between">
                <div>
                  <div class="flex items-center gap-1.5">
                    <p class="text-xs font-black tracking-wider ${isToday ? 'text-[#856428]' : 'text-slate-800'} uppercase">
                      ${dayNames[idx]}
                    </p>
                    ${isToday ? `<span class="text-[9px] font-black uppercase px-1.5 py-0.2 rounded-full bg-[#c5a059] text-white">${isAr ? 'اليوم' : 'Auj'}</span>` : ''}
                  </div>
                  <p class="text-[11px] text-slate-500 font-bold mt-0.5">
                    ${dateObj.getDate()} ${dateObj.toLocaleDateString(locale, { month: 'short' })}
                  </p>
                </div>

                ${State.isAdmin() ? `
                <button onclick="PlanningView.openSchedulerModal('${dateStr}')" title="${isAr ? 'إضافة حصة في هذا اليوم' : 'Ajouter une séance ce jour'}" class="p-1.5 text-slate-400 hover:text-[#856428] hover:bg-white rounded-xl transition-all shadow-2xs">
                  <i data-lucide="plus" class="w-3.5 h-3.5"></i>
                </button>
                ` : ''}
              </div>

              <!-- Sessions List for this day -->
              <div class="space-y-2.5 flex-1 overflow-y-auto pr-0.5">
                ${daySessions.length === 0 ? `
                  ${State.isAdmin() ? `
                  <div onclick="PlanningView.openSchedulerModal('${dateStr}')" class="h-36 rounded-2xl border-2 border-dashed border-[#e8dfd1] hover:border-[#c5a059] hover:bg-white/60 flex flex-col items-center justify-center p-3 text-center cursor-pointer transition-all group">
                    <i data-lucide="plus-circle" class="w-5 h-5 text-slate-300 group-hover:text-[#a27e38] transition-colors mb-1.5"></i>
                    <p class="text-[11px] font-bold text-slate-400 group-hover:text-slate-700 transition-colors">
                      ${isAr ? 'لا توجد حصص' : 'Aucune séance'}
                    </p>
                    <span class="text-[9px] text-slate-400 group-hover:text-[#856428] mt-0.5">+ ${isAr ? 'إضافة' : 'Ajouter'}</span>
                  </div>
                  ` : `
                  <div class="h-36 rounded-2xl border border-dashed border-[#e8dfd1] flex flex-col items-center justify-center p-3 text-center">
                    <p class="text-[11px] font-semibold text-slate-400">${isAr ? 'لا توجد حصص' : 'Aucune séance'}</p>
                  </div>
                  `}
                ` : daySessions.map(s => {
                  const levelLabel = I18n.getLevelLabel(s.level);
                  const groupColor = s.group_color || '#4f46e5';

                  return `
                    <div class="p-3 rounded-2xl border ${s.has_conflict ? 'border-rose-300 bg-rose-50/40' : 'bg-white border-[#ded7ca]'} text-slate-900 shadow-2xs transition-all relative group" style="border-left: 4px solid ${groupColor};">
                      
                      <!-- Top Line: Time & Type Badge -->
                      <div class="flex items-center justify-between text-[10px] font-black pb-1.5 border-b border-black/5 gap-1 flex-wrap">
                        <span class="px-2 py-0.5 rounded-lg font-mono bg-[#f4eee3] text-slate-800">
                          ${s.start_time} — ${s.end_time}
                        </span>
                        ${this.getSessionBadgeHtml(s, isAr)}
                      </div>

                      <!-- Group Name & Info -->
                      <div class="pt-2">
                        <h4 class="text-xs font-black truncate leading-tight flex items-center gap-1.5" style="color: ${groupColor};">
                          <span class="w-2 h-2 rounded-full shrink-0" style="background-color: ${groupColor};"></span>
                          <span class="truncate text-slate-900">${s.group_name}</span>
                        </h4>
                        <div class="flex items-center justify-between mt-1 gap-1">
                          <p class="text-[10px] text-slate-500 font-semibold truncate">📍 ${s.location || 'Salle 1'}</p>
                          <span class="text-[9px] font-bold px-1.5 py-0.2 rounded bg-[#eee7db] text-slate-700 shrink-0">${levelLabel}</span>
                        </div>
                      </div>

                      <!-- Bottom Line: Attendance Status & Actions -->
                      <div class="mt-2.5 pt-2 border-t border-black/5 flex items-center justify-between text-[10px]">
                        <span class="font-bold ${s.is_completed ? 'text-emerald-700' : 'text-slate-500'}">
                          ${s.is_completed ? `✅ ${isAr ? 'تم' : 'Fait'}` : `👥 ${s.student_count} él.`}
                        </span>

                        <div class="flex items-center gap-1">
                          <button onclick="PlanningView.quickTakeAttendance(${s.group_id}, '${s.date}')" title="${isAr ? 'تسجيل الحضور' : "Faire l'appel"}" class="p-1.5 rounded-lg ${s.is_completed ? 'bg-emerald-100 text-emerald-800' : 'bg-[#c5a059]/15 text-[#856428]'} hover:scale-105 transition-transform">
                            <i data-lucide="check-circle" class="w-3.5 h-3.5"></i>
                          </button>
                          
                          ${State.isAdmin() ? `
                          <button onclick="PlanningView.openEditModalByIndex(${s._idx})" title="${isAr ? 'تعديل' : 'Modifier'}" class="p-1.5 rounded-lg bg-slate-100 text-slate-600 hover:bg-slate-200 transition-colors">
                            <i data-lucide="edit-2" class="w-3.5 h-3.5"></i>
                          </button>
                          <button onclick="PlanningView.confirmDirectDeleteByIndex(${s._idx})" title="${isAr ? 'حذف' : 'Supprimer'}" class="p-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 transition-colors">
                            <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
                          </button>
                          ` : ''}
                        </div>
                      </div>

                    </div>
                  `;
                }).join('')}
              </div>

            </div>
          `;
        }).join('')}
      </div>
    `;
  },

  // --- 2. TIMETABLE GRID VIEW (08:00 → 22:00) ---
  renderTimetableGrid(container, labelEl) {
    const weekDays = this.getWeekDates();
    const locale = I18n.currentLang === 'ar' ? 'ar-TN' : 'fr-FR';
    const isAr = I18n.currentLang === 'ar';

    if (labelEl) {
      const opt = { day: 'numeric', month: 'short' };
      labelEl.innerText = `${weekDays[0].toLocaleDateString(locale, opt)} — ${weekDays[6].toLocaleDateString(locale, { ...opt, year: 'numeric' })}`;
    }

    const dayNamesFr = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI', 'DIMANCHE'];
    const dayNamesAr = ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
    const dayNames = isAr ? dayNamesAr : dayNamesFr;
    const todayStr = this.formatLocalDate(new Date());

    const hours = [];
    for (let h = this.minHour; h <= this.maxHour; h++) {
      hours.push(String(h).padStart(2, '0') + ':00');
    }

    const hourRowHeight = 60;
    const totalGridHeight = hours.length * hourRowHeight;

    container.innerHTML = `
      <div class="overflow-x-auto select-none">
        <div class="min-w-[850px]">
          
          <!-- Sticky Header: Days -->
          <div class="grid grid-cols-8 gap-0 border-b border-[#ebd9b5] bg-[#fbf9f4] rounded-2xl overflow-hidden sticky top-0 z-20 shadow-2xs">
            <div class="p-3 text-center border-r border-[#ebd9b5] flex flex-col items-center justify-center bg-[#f7f2e7]">
              <i data-lucide="clock" class="w-4 h-4 text-[#a27e38]"></i>
              <span class="text-[10px] font-black text-slate-500 mt-0.5">${isAr ? 'التوقيت' : 'HEURE'}</span>
            </div>

            ${weekDays.map((dObj, idx) => {
              const dStr = this.formatLocalDate(dObj);
              const isToday = (todayStr === dStr);
              return `
                <div class="p-2.5 sm:p-3 text-center border-r last:border-r-0 border-[#ebd9b5] ${isToday ? 'bg-[#f5ecda] text-[#856428]' : 'text-slate-800'}">
                  <div class="flex items-center justify-center gap-1">
                    <span class="text-xs font-black tracking-wider uppercase">${dayNames[idx]}</span>
                    ${isToday ? `<span class="text-[9px] font-black px-1.5 py-0.2 rounded-full bg-[#c5a059] text-white">${isAr ? 'اليوم' : 'Auj'}</span>` : ''}
                  </div>
                  <p class="text-[11px] font-bold text-slate-500 mt-0.5">
                    ${dObj.getDate()} ${dObj.toLocaleDateString(locale, { month: 'short' })}
                  </p>
                </div>
              `;
            }).join('')}
          </div>

          <!-- Timetable Body Grid -->
          <div class="relative grid grid-cols-8 gap-0 border-b border-l border-r border-[#ede7db] bg-white rounded-b-2xl overflow-hidden" style="height: ${totalGridHeight}px;">
            
            <!-- Left: Hours Axis -->
            <div class="border-r border-[#ebd9b5] bg-[#faf8f5] flex flex-col">
              ${hours.map(h => `
                <div class="h-[60px] border-b border-[#ede7db] pr-2.5 pt-1.5 text-right rtl:text-left rtl:pl-2.5 text-xs font-mono font-bold text-slate-500">
                  ${h}
                </div>
              `).join('')}
            </div>

            <!-- 7 Day Columns -->
            ${weekDays.map((dObj) => {
              const dStr = this.formatLocalDate(dObj);
              const isToday = (todayStr === dStr);
              const daySessions = (this.sessions || [])
                .map((s, globalIdx) => ({ ...s, _idx: globalIdx }))
                .filter(s => s.date === dStr);

              return `
                <div class="relative border-r last:border-r-0 border-[#ede7db] ${isToday ? 'bg-[#fdfbf7]/60' : 'bg-white'} group/col">
                  
                  <!-- Clickable Background Hour Cells -->
                  ${hours.map((h, hIdx) => {
                    const slotHour = String(this.minHour + hIdx).padStart(2, '0') + ':00';
                    return `
                      <div 
                        ${State.isAdmin() ? `onclick="PlanningView.openSchedulerModal('${dStr}', '${slotHour}')"` : ''}
                        class="h-[60px] border-b border-[#f2ece1] ${State.isAdmin() ? 'hover:bg-[#c5a059]/10 cursor-pointer' : ''} transition-colors relative group/cell"
                        title="${State.isAdmin() ? `Ajouter séance ${dStr} à ${slotHour}` : ''}"
                      >
                        ${State.isAdmin() ? `<span class="absolute top-1 left-1.5 text-[9px] font-bold text-[#c5a059] opacity-0 group-hover/cell:opacity-100 transition-opacity pointer-events-none">+ ${slotHour}</span>` : ''}
                      </div>
                    `;
                  }).join('')}

                  <!-- Floating Session Blocks -->
                  ${daySessions.map(s => {
                    const [sH, sM] = (s.start_time || '10:00').split(':').map(Number);
                    const [eH, eM] = (s.end_time || '12:00').split(':').map(Number);
                    
                    const startMinutesFromBase = (sH - this.minHour) * 60 + sM;
                    const durationMinutes = (eH * 60 + eM) - (sH * 60 + sM);
                    
                    const topPx = (startMinutesFromBase / 60) * hourRowHeight;
                    const heightPx = Math.max(48, (durationMinutes / 60) * hourRowHeight - 4);
                    const groupColor = s.group_color || '#4f46e5';

                    return `
                      <div 
                        class="absolute left-1 right-1 rounded-xl p-2 transition-all shadow-xs hover:shadow-md z-10 flex flex-col justify-between overflow-hidden border ${s.has_conflict ? 'border-rose-400 bg-rose-50/90' : 'bg-white border-[#ded7ca]'} text-slate-900"
                        style="top: ${topPx}px; height: ${heightPx}px; border-left: 4px solid ${groupColor};"
                      >
                        <div class="flex items-center justify-between text-[10px] font-black leading-none gap-1">
                          <span class="font-mono px-1.5 py-0.5 rounded bg-black/5 text-slate-800">
                            ${s.start_time} - ${s.end_time}
                          </span>
                          <span class="text-[9px]">${s.is_exception ? '⚡' : (s.is_recurring ? '🔁' : '📅')}</span>
                        </div>

                        <div class="my-auto py-0.5">
                          <h4 class="text-xs font-black truncate leading-tight flex items-center gap-1" style="color: ${groupColor};">
                            <span class="w-2 h-2 rounded-full shrink-0" style="background-color: ${groupColor};"></span>
                            <span class="truncate text-slate-900">${s.group_name}</span>
                          </h4>
                          <p class="text-[10px] text-slate-500 font-medium truncate mt-0.5">
                            📍 ${s.location || 'Salle 1'} • 👥 ${s.student_count} él.
                          </p>
                        </div>

                        <div class="flex items-center justify-between text-[9px] font-bold pt-1 border-t border-black/5" onclick="event.stopPropagation()">
                          <span class="${s.is_completed ? 'text-emerald-700' : 'text-slate-400'}">
                            ${s.is_completed ? `Pointé` : `${Math.floor(durationMinutes / 60)}h${durationMinutes % 60 ? durationMinutes % 60 : ''}`}
                          </span>

                          <div class="flex items-center gap-1">
                            <button onclick="PlanningView.quickTakeAttendance(${s.group_id}, '${s.date}')" title="Faire l'appel" class="p-1 rounded bg-emerald-100 hover:bg-emerald-200 text-emerald-800 transition-colors">
                              <i data-lucide="check-circle" class="w-3 h-3"></i>
                            </button>
                            ${State.isAdmin() ? `
                            <button onclick="PlanningView.openEditModalByIndex(${s._idx})" title="Modifier" class="p-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 transition-colors">
                              <i data-lucide="edit-2" class="w-3 h-3"></i>
                            </button>
                            <button onclick="PlanningView.confirmDirectDeleteByIndex(${s._idx})" title="Supprimer" class="p-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 transition-colors">
                              <i data-lucide="trash-2" class="w-2.5 h-2.5"></i>
                            </button>
                            ` : ''}
                          </div>
                        </div>

                      </div>
                    `;
                  }).join('')}

                </div>
              `;
            }).join('')}

          </div>
        </div>
      </div>
    `;
  },

  // --- 3. LIST VIEW ---
  renderListView(container, labelEl) {
    const isAr = I18n.currentLang === 'ar';
    const dayNamesFr = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
    const dayNamesAr = ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
    const dayNames = isAr ? dayNamesAr : dayNamesFr;

    const weekDays = this.getWeekDates();
    const locale = isAr ? 'ar-TN' : 'fr-FR';
    if (labelEl) {
      const opt = { day: 'numeric', month: 'short' };
      labelEl.innerText = `${weekDays[0].toLocaleDateString(locale, opt)} — ${weekDays[6].toLocaleDateString(locale, { ...opt, year: 'numeric' })}`;
    }

    const sessions = (this.sessions || [])
      .map((s, globalIdx) => ({ ...s, _idx: globalIdx }))
      .sort((a, b) => (a.date || '').localeCompare(b.date || '') || (a.start_time || '').localeCompare(b.start_time || ''));

    if (sessions.length === 0) {
      container.innerHTML = `
        <div class="p-12 text-center text-slate-400 text-sm">
          <i data-lucide="calendar" class="w-10 h-10 mx-auto text-slate-300 mb-2"></i>
          <p class="font-bold text-slate-700">${isAr ? 'لا توجد حصص مسجلة' : 'Aucune séance pour cette semaine'}</p>
          <p class="text-xs text-slate-400 mt-1">${isAr ? 'أضف حصة قارة أو استثنائية للبدء.' : 'Ajoutez une séance récurrente ou ponctuelle.'}</p>
          ${State.isAdmin() ? `
          <button onclick="PlanningView.openSchedulerModal()" class="mt-4 px-4 py-2.5 btn-gold-action text-xs font-black">
            + ${isAr ? 'إضافة حصة' : 'Ajouter une séance'}
          </button>
          ` : ''}
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="overflow-x-auto">
        <table class="w-full text-left rtl:text-right text-xs sm:text-sm">
          <thead class="bg-[#faf8f5] text-slate-500 font-bold uppercase text-[11px] tracking-wider border-b border-[#ede7db]">
            <tr>
              <th class="px-5 py-3.5">${isAr ? 'التاريخ واليوم' : 'Date & Jour'}</th>
              <th class="px-5 py-3.5">${I18n.t('session_time')}</th>
              <th class="px-5 py-3.5">${I18n.t('session_group')}</th>
              <th class="px-5 py-3.5">${isAr ? 'النوع' : 'Type'}</th>
              <th class="px-5 py-3.5">${isAr ? 'القاعة' : 'Salle'}</th>
              <th class="px-5 py-3.5">${I18n.t('students')}</th>
              <th class="px-5 py-3.5 text-right rtl:text-left">${I18n.t('actions')}</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#f2ece1]">
            ${sessions.map(s => {
              const dObj = new Date(s.date + 'T00:00:00');
              const dayIdx = (dObj.getDay() === 0) ? 6 : dObj.getDay() - 1;
              const dayName = dayNames[dayIdx] || '';
              return `
                <tr class="hover:bg-[#fdfbf7] transition-colors">
                  <td class="px-5 py-4 font-black text-slate-900">
                    <span class="text-xs font-black uppercase text-[#856428]">${dayName}</span>
                    <span class="text-xs text-slate-500 font-medium block">${s.date}</span>
                  </td>
                  <td class="px-5 py-4 font-mono font-bold text-slate-700">${s.start_time} — ${s.end_time}</td>
                  <td class="px-5 py-4 font-black text-slate-900">
                    <div class="flex items-center gap-1.5">
                      <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background-color: ${s.group_color || '#4f46e5'};"></span>
                      <span>${s.group_name}</span>
                      <span class="text-[10px] font-bold px-2 py-0.5 rounded bg-[#eee7db] text-slate-700">${s.level}</span>
                    </div>
                  </td>
                  <td class="px-5 py-4">${this.getSessionBadgeHtml(s, isAr)}</td>
                  <td class="px-5 py-4 text-slate-600 font-medium">📍 ${s.location || 'Salle 1'}</td>
                  <td class="px-5 py-4 font-bold">${s.student_count || 0} élèves</td>
                  <td class="px-5 py-4 text-right rtl:text-left">
                    <div class="flex items-center justify-end rtl:justify-start gap-2">
                      <button onclick="PlanningView.quickTakeAttendance(${s.group_id}, '${s.date}')" class="p-1.5 text-emerald-700 hover:bg-emerald-50 rounded-xl transition-colors" title="Faire l'appel">
                        <i data-lucide="check-circle" class="w-4 h-4"></i>
                      </button>
                      ${State.isAdmin() ? `
                      <button onclick="PlanningView.openEditModalByIndex(${s._idx})" class="p-1.5 text-slate-400 hover:text-[#a27e38] rounded-xl transition-colors" title="Modifier">
                        <i data-lucide="edit-3" class="w-4 h-4"></i>
                      </button>
                      <button onclick="PlanningView.confirmDirectDeleteByIndex(${s._idx})" class="px-2.5 py-1 text-xs font-bold text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-xl border border-rose-200 flex items-center gap-1 transition-colors" title="Supprimer">
                        <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
                        <span>${isAr ? 'حذف' : 'Supprimer'}</span>
                      </button>
                      ` : ''}
                    </div>
                  </td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
      </div>
    `;
  },

  async quickTakeAttendance(groupId, dateStr) {
    if (window.AttendanceView && AttendanceView.openForGroupAndDate) {
      AttendanceView.openForGroupAndDate(groupId, dateStr);
    } else {
      window.location.hash = `#attendance?group_id=${groupId}&date=${dateStr}`;
    }
  },

  // --- 4. ADD SESSION MODAL (RECURRING WEEKLY OR PUNCTUAL) ---
  openSchedulerModal(defaultDateStr = null, defaultStartHour = null) {
    if (!State.isAdmin()) return;
    const groups = State.groups || [];
    const isAr = I18n.currentLang === 'ar';

    const weekDates = this.getWeekDates();
    const refDateStr = defaultDateStr || this.formatLocalDate(new Date());
    const refDateObj = new Date(refDateStr + 'T00:00:00');
    const defaultDayIdx = (refDateObj.getDay() === 0) ? 6 : refDateObj.getDay() - 1;

    const startTime = defaultStartHour || '08:00';
    const [h, m] = startTime.split(':').map(Number);
    const endH = Math.min(22, h + 2);
    const endTime = `${String(endH).padStart(2, '0')}:${String(m).padStart(2, '0')}`;

    const dayNames = isAr
      ? ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']
      : ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];

    Modal.open({
      title: isAr ? '🗓️ برمجة حصة دراسية' : '🗓️ Programmer une séance',
      size: 'max-w-lg',
      html: `
        <form id="scheduler-form" class="space-y-4">
          
          <!-- Group Select -->
          <div>
            <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'الفوج *' : 'Groupe *'}</label>
            <select id="sched-group-id" required class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 bg-white font-bold text-slate-900">
              <option value="">-- ${isAr ? 'اختر الفوج' : 'Sélectionner un groupe'} --</option>
              ${groups.map(g => {
                const levelLabel = I18n.getLevelLabel(g.level);
                return `
                  <option value="${g.id}">
                    ${g.name} (${levelLabel} • ${g.student_count || 0} él.)
                  </option>
                `;
              }).join('')}
            </select>
          </div>

          <!-- Repeat Type Toggle -->
          <div class="p-3 bg-[#faf8f4] rounded-2xl border border-[#ebd9b5]/80 space-y-2">
            <label class="block text-xs font-bold text-slate-800 uppercase">${isAr ? 'نوع التكرار *' : 'Type de répétition *'}</label>
            <div class="grid grid-cols-2 gap-2">
              <label class="cursor-pointer">
                <input type="radio" name="sched-repeat-mode" value="weekly" checked class="sr-only peer">
                <div class="p-2.5 rounded-xl border border-[#ded7ca] bg-white peer-checked:bg-[#c5a059] peer-checked:text-white peer-checked:border-[#9f7932] text-xs font-bold text-center transition-all">
                  🔁 ${isAr ? 'كل أسبوع (قارة)' : 'Chaque semaine'}
                </div>
              </label>
              <label class="cursor-pointer">
                <input type="radio" name="sched-repeat-mode" value="once" class="sr-only peer">
                <div class="p-2.5 rounded-xl border border-[#ded7ca] bg-white peer-checked:bg-slate-800 peer-checked:text-white peer-checked:border-slate-900 text-xs font-bold text-center transition-all">
                  📅 ${isAr ? 'مرة واحدة فقط' : 'Séance ponctuelle'}
                </div>
              </label>
            </div>
          </div>

          <!-- Recurring Weekday Selector -->
          <div id="sched-weekly-block" class="space-y-3">
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'اليوم الأسبوعي *' : 'Jour de la semaine *'}</label>
              <select id="sched-day-of-week" class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 bg-white font-bold text-slate-900">
                ${dayNames.map((name, idx) => `<option value="${idx}" ${idx === defaultDayIdx ? 'selected' : ''}>${isAr ? 'كل' : 'Chaque'} ${name}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'تاريخ البداية (الأسبوع المعني)' : 'À partir du (début de la récurrence)'}</label>
              <input id="sched-start-date" type="date" value="${this.formatLocalDate(weekDates[0])}" class="w-full px-3.5 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-bold bg-white">
              <p class="text-[11px] text-slate-500 mt-1">${isAr ? 'ستظهر الحصة أوتوماتيكياً في هذا الأسبوع وجميع الأسابيع القادمة.' : 'Apparaît automatiquement cette semaine et toutes les semaines suivantes.'}</p>
            </div>
          </div>

          <!-- Punctual Single Date Selector -->
          <div id="sched-once-block" class="hidden">
            <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'تاريخ الحصة *' : 'Date de la séance *'}</label>
            <input id="sched-date" type="date" value="${refDateStr}" class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-bold bg-white">
          </div>

          <!-- Hours & Duration -->
          <div class="space-y-2">
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'وقت البداية *' : 'Heure de début *'}</label>
                <input id="sched-start-time" type="time" required value="${startTime}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-mono font-bold">
              </div>
              <div>
                <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'وقت النهاية *' : 'Heure de fin *'}</label>
                <input id="sched-end-time" type="time" required value="${endTime}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-mono font-bold">
              </div>
            </div>

            <!-- Quick Duration Chips -->
            <div class="flex items-center gap-1.5 pt-0.5">
              <span class="text-[10px] text-slate-400 font-bold uppercase">${isAr ? 'المدة :' : 'Durée :'}</span>
              <button type="button" onclick="PlanningView.setDuration(60)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">1h00</button>
              <button type="button" onclick="PlanningView.setDuration(90)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">1h30</button>
              <button type="button" onclick="PlanningView.setDuration(120)" class="px-2.5 py-1 rounded-lg bg-[#c5a059] text-white text-[10px] font-black transition-colors">2h00</button>
              <button type="button" onclick="PlanningView.setDuration(150)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">2h30</button>
            </div>
          </div>

          <!-- Location & Topic -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'القاعة' : 'Salle / Lieu'}</label>
              <input id="sched-location" type="text" value="Salle 1" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-medium">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'الموضوع (اختياري)' : 'Sujet / Chapitre'}</label>
              <input id="sched-topic" type="text" placeholder="${isAr ? 'مثال: الدوال...' : 'ex: Fonctions...'}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-medium">
            </div>
          </div>

          <!-- Footer Buttons -->
          <div class="flex items-center justify-end gap-2.5 pt-4 border-t border-[#ede7db]">
            <button type="button" onclick="Modal.close()" class="px-4 py-2 text-xs sm:text-sm font-semibold text-slate-600 hover:bg-[#ede5d8] rounded-2xl transition-colors">
              ${isAr ? 'إلغاء' : 'Annuler'}
            </button>
            <button type="submit" class="px-5 py-2.5 btn-gold-action text-xs sm:text-sm font-black flex items-center gap-1.5">
              <i data-lucide="calendar-check" class="w-4 h-4"></i>
              <span>${isAr ? 'حفظ البرمجة' : 'Enregistrer'}</span>
            </button>
          </div>
        </form>
      `,
      onOpen: (content) => {
        if (window.lucide) lucide.createIcons();

        const weeklyBlock = content.querySelector('#sched-weekly-block');
        const onceBlock = content.querySelector('#sched-once-block');
        const modeRadios = content.querySelectorAll('input[name="sched-repeat-mode"]');
        const groupSelect = content.querySelector('#sched-group-id');
        const locInput = content.querySelector('#sched-location');

        modeRadios.forEach(r => {
          r.addEventListener('change', () => {
            if (r.value === 'weekly' && r.checked) {
              weeklyBlock.classList.remove('hidden');
              onceBlock.classList.add('hidden');
            } else {
              weeklyBlock.classList.add('hidden');
              onceBlock.classList.remove('hidden');
            }
          });
        });

        // Pre-fill room from group
        groupSelect.addEventListener('change', () => {
          const g = groups.find(item => item.id === parseInt(groupSelect.value));
          if (g && g.location) locInput.value = g.location;
        });

        const form = content.querySelector('#scheduler-form');
        form.addEventListener('submit', async (e) => {
          e.preventDefault();
          const groupId = parseInt(groupSelect.value);
          if (!groupId) {
            Toast.error(isAr ? 'يرجى اختيار الفوج' : 'Veuillez sélectionner un groupe.');
            return;
          }
          const mode = content.querySelector('input[name="sched-repeat-mode"]:checked').value;
          const isRecurring = (mode === 'weekly');
          const dayOfWeek = parseInt(content.querySelector('#sched-day-of-week').value);
          const startDate = content.querySelector('#sched-start-date').value;
          const onceDate = content.querySelector('#sched-date').value;
          const startTime = content.querySelector('#sched-start-time').value;
          const endTime = content.querySelector('#sched-end-time').value;
          const location = locInput.value.trim() || 'Salle 1';
          const topic = content.querySelector('#sched-topic').value.trim() || null;

          const payload = {
            group_id: groupId,
            is_recurring: isRecurring,
            day_of_week: isRecurring ? dayOfWeek : null,
            start_date: isRecurring ? startDate : null,
            date: isRecurring ? null : onceDate,
            start_time: startTime,
            end_time: endTime,
            location: location,
            topic: topic,
            force: false
          };

          const submitRequest = async (reqPayload) => {
            await API.post('/api/sessions', reqPayload);
            Toast.success(isRecurring
              ? (isAr ? 'تمت برمجة الحصة الأسبوعية القارة بنجاح !' : 'Séance hebdomadaire récurrente enregistrée !')
              : (isAr ? 'تمت إضافة الحصة بنجاح.' : 'Séance ponctuelle enregistrée !')
            );
            Modal.close();
            await State.loadInitialData();
            await PlanningView.loadSessions();
          };

          try {
            await submitRequest(payload);
          } catch (err) {
            if (err.message && (err.message.toLowerCase().includes('chevauchement') || err.message.toLowerCase().includes('conflit') || err.message.toLowerCase().includes('identique'))) {
              Modal.confirm({
                title: isAr ? 'تعارض في التوقيت' : "Conflit d'horaire détecté",
                message: `${err.message}. ${isAr ? 'هل تريد فرض الحفظ رغم التعارض ؟' : 'Voulez-vous tout de même enregistrer malgré ce conflit ?'}`,
                confirmText: isAr ? 'نعم، فرض الحفظ' : 'Oui, forcer',
                cancelText: isAr ? 'تعديل' : 'Modifier',
                onConfirm: async () => {
                  try {
                    payload.force = true;
                    await submitRequest(payload);
                  } catch (e2) {
                    Toast.error(e2.message);
                  }
                }
              });
            } else {
              Toast.error(err.message || "Erreur lors de l'enregistrement.");
            }
          }
        });
      }
    });
  },

  // --- 5. EDIT MODAL (SINGLE OCCURRENCE EXCEPTION OR WHOLE SERIES OR PUNCTUAL) ---
  openEditModalByIndex(idx) {
    if (!State.isAdmin()) return;
    const session = (this.sessions || [])[idx];
    if (!session) return;

    const isAr = I18n.currentLang === 'ar';
    const groups = State.groups || [];
    const dayNames = isAr
      ? ['الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']
      : ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];

    const sessDateObj = new Date(session.date + 'T00:00:00');
    const currentDayIdx = (sessDateObj.getDay() === 0) ? 6 : sessDateObj.getDay() - 1;

    Modal.open({
      title: `${isAr ? 'تعديل الحصة' : 'Modifier la séance'} : ${session.group_name}`,
      size: 'max-w-lg',
      html: `
        <form id="edit-scheduler-form" class="space-y-4">
          
          <div class="p-3 bg-[#faf8f5] rounded-2xl border border-[#ede7db] flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="w-3 h-3 rounded-full" style="background-color: ${session.group_color || '#4f46e5'};"></span>
              <strong class="text-sm font-black text-slate-900">${session.group_name}</strong>
              <span class="text-xs font-bold px-2 py-0.5 rounded bg-[#eee7db] text-slate-700">${session.level}</span>
            </div>
            ${this.getSessionBadgeHtml(session, isAr)}
          </div>

          ${session.is_recurring ? `
          <div class="p-3 bg-amber-50/70 rounded-2xl border border-amber-200 space-y-2">
            <label class="block text-xs font-bold text-amber-900 uppercase">${isAr ? 'نطاق التعديل *' : 'Portée de la modification *'}</label>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <label class="cursor-pointer">
                <input type="radio" name="edit-scope" value="single" checked class="sr-only peer">
                <div class="p-2.5 rounded-xl border border-amber-200 bg-white peer-checked:bg-indigo-600 peer-checked:text-white peer-checked:border-indigo-700 text-xs font-bold text-center transition-all">
                  ⚡ ${isAr ? 'هذه الحصة فقط (استثناء)' : 'Cette séance uniquement'}
                </div>
              </label>
              <label class="cursor-pointer">
                <input type="radio" name="edit-scope" value="series" class="sr-only peer">
                <div class="p-2.5 rounded-xl border border-amber-200 bg-white peer-checked:bg-[#c5a059] peer-checked:text-white peer-checked:border-[#9f7932] text-xs font-bold text-center transition-all">
                  🔁 ${isAr ? 'السلسلة كاملة (كل أسبوع)' : 'Toute la série hebdomadaire'}
                </div>
              </label>
            </div>
            <p class="text-[11px] text-amber-800" id="edit-scope-hint">
              ${isAr ? 'سيتم تعديل هذا التاريخ فقط وتبقى بقية الأسابيع كما هي.' : 'Modifie uniquement cette date comme exception. Les autres semaines restent inchangées.'}
            </p>
          </div>
          ` : ''}

          <!-- Group Select -->
          <div>
            <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'الفوج *' : 'Groupe *'}</label>
            <select id="edit-group-id" required class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 bg-white font-bold text-slate-900">
              ${groups.map(g => `
                <option value="${g.id}" ${g.id === session.group_id ? 'selected' : ''}>
                  ${g.name} (${g.level})
                </option>
              `).join('')}
            </select>
          </div>

          <!-- Date (for single/punctual) -->
          <div id="edit-single-date-wrap">
            <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'تاريخ الحصة *' : 'Date de la séance *'}</label>
            <input id="edit-date" type="date" value="${session.date}" class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-bold bg-white">
          </div>

          <!-- Day of week (for series edit) -->
          ${session.is_recurring ? `
          <div id="edit-series-day-wrap" class="hidden">
            <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'اليوم القار الجديد *' : 'Nouveau jour fixe de la série *'}</label>
            <select id="edit-day-of-week" class="w-full px-3.5 py-2.5 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 bg-white font-bold text-slate-900">
              ${dayNames.map((name, dIdx) => `<option value="${dIdx}" ${dIdx === currentDayIdx ? 'selected' : ''}>${isAr ? 'كل' : 'Chaque'} ${name}</option>`).join('')}
            </select>
          </div>
          ` : ''}

          <!-- Hours & Duration -->
          <div class="space-y-2">
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'وقت البداية *' : 'Heure de début *'}</label>
                <input id="edit-start-time" type="time" required value="${session.start_time}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-mono font-bold">
              </div>
              <div>
                <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'وقت النهاية *' : 'Heure de fin *'}</label>
                <input id="edit-end-time" type="time" required value="${session.end_time}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-mono font-bold">
              </div>
            </div>

            <div class="flex items-center gap-1.5 pt-0.5">
              <span class="text-[10px] text-slate-400 font-bold uppercase">${isAr ? 'المدة :' : 'Durée :'}</span>
              <button type="button" onclick="PlanningView.setEditDuration(60)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">1h00</button>
              <button type="button" onclick="PlanningView.setEditDuration(90)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">1h30</button>
              <button type="button" onclick="PlanningView.setEditDuration(120)" class="px-2.5 py-1 rounded-lg bg-[#c5a059] text-white text-[10px] font-black transition-colors">2h00</button>
              <button type="button" onclick="PlanningView.setEditDuration(150)" class="px-2.5 py-1 rounded-lg bg-[#eee7db] hover:bg-[#c5a059] hover:text-white text-[10px] font-black transition-colors">2h30</button>
            </div>
          </div>

          <!-- Location & Topic -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'القاعة' : 'Salle / Lieu'}</label>
              <input id="edit-location" type="text" value="${session.location || 'Salle 1'}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-medium">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-700 uppercase mb-1.5">${isAr ? 'الموضوع' : 'Sujet'}</label>
              <input id="edit-topic" type="text" value="${session.topic || ''}" class="w-full px-3 py-2 text-sm border border-[#ded7ca] rounded-2xl focus:ring-2 focus:ring-[#c5a059]/40 font-medium">
            </div>
          </div>

          <!-- Footer Buttons -->
          <div class="flex items-center justify-between pt-4 border-t border-[#ede7db]">
            <button type="button" onclick="Modal.close(); PlanningView.confirmDirectDeleteByIndex(${idx})" class="px-3.5 py-2 text-xs font-bold text-rose-600 hover:bg-rose-50 rounded-2xl transition-colors flex items-center gap-1.5">
              <i data-lucide="trash-2" class="w-4 h-4"></i>
              <span>${isAr ? 'حذف' : 'Supprimer'}</span>
            </button>

            <div class="flex items-center gap-2">
              <button type="button" onclick="Modal.close()" class="px-4 py-2 text-xs sm:text-sm font-semibold text-slate-600 hover:bg-[#ede5d8] rounded-2xl transition-colors">
                ${isAr ? 'إلغاء' : 'Annuler'}
              </button>
              <button type="submit" class="px-5 py-2.5 btn-gold-action text-xs sm:text-sm font-black flex items-center gap-1.5">
                <i data-lucide="check" class="w-4 h-4"></i>
                <span>${isAr ? 'حفظ التعديل' : 'Enregistrer'}</span>
              </button>
            </div>
          </div>
        </form>
      `,
      onOpen: (content) => {
        if (window.lucide) lucide.createIcons();

        const scopeRadios = content.querySelectorAll('input[name="edit-scope"]');
        const singleDateWrap = content.querySelector('#edit-single-date-wrap');
        const seriesDayWrap = content.querySelector('#edit-series-day-wrap');
        const scopeHint = content.querySelector('#edit-scope-hint');

        scopeRadios.forEach(r => {
          r.addEventListener('change', () => {
            if (r.value === 'series' && r.checked) {
              if (singleDateWrap) singleDateWrap.classList.add('hidden');
              if (seriesDayWrap) seriesDayWrap.classList.remove('hidden');
              if (scopeHint) scopeHint.innerText = isAr
                ? 'سيتم تحديث كل السلسلة الأسبوعية من الآن فصاعداً.'
                : 'Modifie définitivement l\'horaire fixe de toute la série chaque semaine.';
            } else {
              if (singleDateWrap) singleDateWrap.classList.remove('hidden');
              if (seriesDayWrap) seriesDayWrap.classList.add('hidden');
              if (scopeHint) scopeHint.innerText = isAr
                ? 'سيتم تعديل هذا التاريخ فقط وتبقى بقية الأسابيع كما هي.'
                : 'Modifie uniquement cette date comme exception. Les autres semaines restent inchangées.';
            }
          });
        });

        const form = content.querySelector('#edit-scheduler-form');
        form.addEventListener('submit', async (e) => {
          e.preventDefault();
          const checkedScope = content.querySelector('input[name="edit-scope"]:checked');
          const scope = checkedScope ? checkedScope.value : 'single';

          const groupId = parseInt(content.querySelector('#edit-group-id').value);
          const dateStr = content.querySelector('#edit-date').value;
          const daySelect = content.querySelector('#edit-day-of-week');
          const dayOfWeek = daySelect ? parseInt(daySelect.value) : null;
          const startTime = content.querySelector('#edit-start-time').value;
          const endTime = content.querySelector('#edit-end-time').value;
          const location = content.querySelector('#edit-location').value.trim() || 'Salle 1';
          const topic = content.querySelector('#edit-topic').value.trim() || null;

          const sendEdit = async (forceFlag = false) => {
            if (scope === 'series' && session.recurring_id) {
              await API.put(`/api/sessions/recurring/${session.recurring_id}`, {
                group_id: groupId,
                day_of_week: dayOfWeek !== null ? dayOfWeek : currentDayIdx,
                start_time: startTime,
                end_time: endTime,
                location: location,
                topic: topic,
                force: forceFlag
              });
              Toast.success(isAr ? 'تم تحديث السلسلة الأسبوعية بالكامل !' : 'Toute la série récurrente a été mise à jour !');
            } else if (session.id) {
              await API.put(`/api/sessions/${session.id}`, {
                group_id: groupId,
                date: dateStr,
                start_time: startTime,
                end_time: endTime,
                location: location,
                topic: topic,
                scope: 'single',
                force: forceFlag
              });
              Toast.success(isAr ? 'تم تعديل الحصة بنجاح.' : 'Séance mise à jour avec succès !');
            } else {
              // Virtual recurring occurrence -> create single-occurrence exception
              await API.post('/api/sessions/occurrence/exception', {
                recurring_id: session.recurring_id,
                original_date: session.original_date || session.date,
                group_id: groupId,
                date: dateStr,
                start_time: startTime,
                end_time: endTime,
                location: location,
                topic: topic,
                scope: 'single',
                force: forceFlag
              });
              Toast.success(isAr ? 'تم تسجيل التعديل الاستثنائي لهذه الحصة.' : 'Exception enregistrée pour cette occurrence uniquement !');
            }

            Modal.close();
            await State.loadInitialData();
            await PlanningView.loadSessions();
          };

          try {
            await sendEdit(false);
          } catch (err) {
            if (err.message && (err.message.toLowerCase().includes('chevauchement') || err.message.toLowerCase().includes('conflit'))) {
              Modal.confirm({
                title: isAr ? 'تعارض في التوقيت' : "Conflit d'horaire détecté",
                message: `${err.message}. ${isAr ? 'هل تريد فرض الحفظ رغم التعارض ؟' : 'Voulez-vous forcer cette modification malgré le conflit ?'}`,
                confirmText: isAr ? 'نعم، فرض' : 'Oui, forcer',
                cancelText: isAr ? 'إلغاء' : 'Annuler',
                onConfirm: async () => {
                  try {
                    await sendEdit(true);
                  } catch (e2) {
                    Toast.error(e2.message);
                  }
                }
              });
            } else {
              Toast.error(err.message || 'Erreur lors de la mise à jour.');
            }
          }
        });
      }
    });
  },

  openEditModal(sessionId) {
    const idx = (this.sessions || []).findIndex(s => s.id === sessionId);
    if (idx !== -1) this.openEditModalByIndex(idx);
  },

  setDuration(minutes) {
    const startInput = document.getElementById('sched-start-time');
    const endInput = document.getElementById('sched-end-time');
    if (!startInput || !endInput) return;
    const [h, m] = startInput.value.split(':').map(Number);
    const totalStartMinutes = h * 60 + m;
    const totalEndMinutes = Math.min(22 * 60, totalStartMinutes + minutes);
    const endH = Math.floor(totalEndMinutes / 60);
    const endM = totalEndMinutes % 60;
    endInput.value = `${String(endH).padStart(2, '0')}:${String(endM).padStart(2, '0')}`;
  },

  setEditDuration(minutes) {
    const startInput = document.getElementById('edit-start-time');
    const endInput = document.getElementById('edit-end-time');
    if (!startInput || !endInput) return;
    const [h, m] = startInput.value.split(':').map(Number);
    const totalStartMinutes = h * 60 + m;
    const totalEndMinutes = Math.min(22 * 60, totalStartMinutes + minutes);
    const endH = Math.floor(totalEndMinutes / 60);
    const endM = totalEndMinutes % 60;
    endInput.value = `${String(endH).padStart(2, '0')}:${String(endM).padStart(2, '0')}`;
  },

  // --- 6. DELETE OCCURRENCE OR ENTIRE SERIES ---
  confirmDirectDeleteByIndex(idx) {
    if (!State.isAdmin()) return;
    const session = (this.sessions || [])[idx];
    if (!session) return;

    const isAr = I18n.currentLang === 'ar';

    if (session.is_recurring && session.recurring_id) {
      Modal.open({
        title: isAr ? '🗑️ حذف حصة أسبوعية' : '🗑️ Supprimer une séance récurrente',
        size: 'max-w-md',
        html: `
          <div class="space-y-4">
            <p class="text-xs sm:text-sm text-slate-600">
              ${isAr
                ? `حصة <strong>${session.group_name}</strong> (${session.date} · ${session.start_time}–${session.end_time}) جزء من سلسلة أسبوعية قارة.`
                : `La séance de <strong>${session.group_name}</strong> (${session.date} · ${session.start_time}–${session.end_time}) fait partie d'une série hebdomadaire récurrente.`}
            </p>
            <div class="space-y-2.5">
              <button type="button" id="del-single-occ-btn" class="w-full p-3.5 rounded-2xl border border-amber-200 bg-amber-50 hover:bg-amber-100 text-amber-900 text-left rtl:text-right transition-all">
                <p class="text-xs font-black">⚡ ${isAr ? `حذف هذه الحصة فقط (${session.date})` : `Supprimer uniquement cette séance (${session.date})`}</p>
                <p class="text-[11px] opacity-80 mt-0.5">${isAr ? 'تبقى الحصص في الأسابيع القادمة كما هي.' : 'Les autres semaines de la série resteront intactes.'}</p>
              </button>
              <button type="button" id="del-whole-series-btn" class="w-full p-3.5 rounded-2xl border border-rose-200 bg-rose-50 hover:bg-rose-100 text-rose-900 text-left rtl:text-right transition-all">
                <p class="text-xs font-black">🔁 ${isAr ? 'حذف السلسلة كاملة' : 'Supprimer toute la série récurrente'}</p>
                <p class="text-[11px] opacity-80 mt-0.5">${isAr ? 'إلغاء التكرار الأسبوعي نهائياً (مع حفظ سجل الحضور السابق).' : "Supprime la règle de récurrence (l'historique des présences passées est préservé)."}</p>
              </button>
            </div>
            <div class="flex justify-end pt-2">
              <button type="button" onclick="Modal.close()" class="px-4 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100 rounded-xl">${isAr ? 'إلغاء' : 'Annuler'}</button>
            </div>
          </div>
        `,
        onOpen: (content) => {
          content.querySelector('#del-single-occ-btn').addEventListener('click', async () => {
            try {
              if (session.id) {
                await API.delete(`/api/sessions/${session.id}?scope=single`);
              } else {
                await API.post('/api/sessions/occurrence/cancel', {
                  recurring_id: session.recurring_id,
                  original_date: session.original_date || session.date
                });
              }
              Toast.success(isAr ? 'تم حذف هذه الحصة فقط.' : 'Occurrence supprimée pour cette date.');
              Modal.close();
              await PlanningView.loadSessions();
            } catch (e) {
              Toast.error(e.message || 'Erreur lors de la suppression.');
            }
          });

          content.querySelector('#del-whole-series-btn').addEventListener('click', async () => {
            try {
              await API.delete(`/api/sessions/recurring/${session.recurring_id}`);
              Toast.success(isAr ? 'تم حذف السلسلة الأسبوعية بالكامل.' : 'Série récurrente supprimée.');
              Modal.close();
              await State.loadInitialData();
              await PlanningView.loadSessions();
            } catch (e) {
              Toast.error(e.message || 'Erreur lors de la suppression.');
            }
          });
        }
      });
      return;
    }

    // Punctual single session deletion
    Modal.confirm({
      title: isAr ? '🗑️ تأكيد حذف الحصة' : '🗑️ Confirmation de suppression',
      message: isAr 
        ? `هل أنت متأكد من رغبتك في حذف حصة "${session.group_name}" بتاريخ ${session.date} ؟` 
        : `Êtes-vous sûr de vouloir supprimer la séance de "${session.group_name}" (${session.date}) ?`,
      confirmText: isAr ? '🗑 حذف الحصة' : '🗑 Supprimer',
      cancelText: isAr ? 'إلغاء' : 'Annuler',
      confirmClass: 'bg-rose-600 hover:bg-rose-700 text-white font-bold',
      onConfirm: async () => {
        try {
          await API.delete(`/api/sessions/${session.id}`);
          Toast.success(isAr ? 'تم حذف الحصة بنجاح.' : 'Séance supprimée avec succès.');
          await PlanningView.loadSessions();
        } catch (e) {
          Toast.error(e.message || (isAr ? 'حدث خطأ أثناء الحذف.' : 'Erreur lors de la suppression.'));
        }
      }
    });
  },

  confirmDirectDelete(sessionId, groupName = '', dateStr = '') {
    const idx = (this.sessions || []).findIndex(s => s.id === sessionId);
    if (idx !== -1) {
      this.confirmDirectDeleteByIndex(idx);
    }
  }
};
