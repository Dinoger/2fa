// 2FA System — клиентская логика
const MESSENGER_NAMES = { telegram:'Telegram', vkteams:'VK Teams', email:'Email', yandex:'Яндекс', max:'Max', express:'eXpress', compass:'Compass', r7command:'Р7-Команда', squadus:'Squadus', trueconf:'TrueConf', dialog:'Dialog', sberjazz:'SberJazz', roschat:'Росчат', pachka:'Пачка' };
// Состояние приложения
let sessionId = null;
let currentUser = null;
let userId = null;
let messengerTypeForOTP = null;
let otpResendTimer = null;
let lang = 'ru';

const i18n = {
    ru: {
        login_tab: 'Вход',
        register_tab: 'Регистрация',
        login_title: 'Вход в систему',
        login_btn: 'Войти',
        reg_title: 'Регистрация',
        reg_btn: 'Зарегистрироваться',
        username_label: 'Логин',
        password_label: 'Пароль',
        confirm_label: 'Подтверждение пароля',
        attach_title: 'Привязка мессенджеров',
        select_method: 'Выбор метода 2FA',
        select_method_desc: 'Выберите способ получения одноразового кода',
        send_code: 'Отправить код подтверждения',
        verify: 'Подтвердить',
        continue: 'Продолжить →',
        back: '← Назад к настройкам',
        back_method: '← Другой метод',
        logout: 'Выйти из системы',
        email: 'Email',
        setup_totp: 'Настроить TOTP',
        disable_totp: 'Отключить TOTP',
        totp_setup_title: 'Google Authenticator',
        totp_login_title: 'Введите код из приложения',
        totp_login_desc: 'Откройте Google Authenticator и введите 6-значный код',
        totp_verify_btn: 'Подтвердить и активировать',
        otp_title: 'Введите код',
        otp_desc: 'Код отправлен в выбранный мессенджер',
        otp_label: '6-значный код подтверждения',
        otp_verify_btn: 'Подтвердить',
        resend: 'Отправить код повторно',
        status: 'Статус',
        close: 'Закрыть',
        system_status: 'Статус системы',
        success_title: 'Доступ разрешён',
        success_desc: 'Двухфакторная аутентификация пройдена успешно',
        session_active: 'Сессия активна',
        session_hint: 'Вы можете закрыть это окно',
        attach_btn: 'Привязать мессенджер',
        totp_qr_hint: 'Отсканируйте QR-код в приложении Google Authenticator',
        totp_code_label: 'Код из приложения',
        attach_placeholder_telegram: '@username или числовой chat_id',
        attach_placeholder_email: 'your@email.com',
        attach_placeholder_default: 'ID пользователя в системе',
        attach_hint_email: 'Введите email для получения кодов',
        attach_hint_default: 'Введите ваш ID в ',
        step1_label: 'Вход',
        step2_label: 'Привязка',
        step3_label: 'Подтверждение',
        logo_subtitle: 'Двухфакторная аутентификация через мессенджеры',
        step3_title: 'Подтверждение',
        method_label: 'Метод',
        info_howto_title: 'Как получить ID в мессенджере?',
        info_telegram: 'введите @username Telegram',
        info_telegram_hint: 'введите @username или chat_id',
        info_vkteams_hint: 'ID пользователя в системе (после первого сообщения боту)',
        info_email_hint: 'введите ваш email адрес',
        info_corp_hint: 'ID в корпоративной системе (требуется доступ)',
        info_noapi_hint: 'нет публичного Bot API — только MOCK',
        setup_totp_btn: 'Настроить Google Authenticator',
        send_code_btn: 'Отправить код подтверждения',
        enter_totp_code: 'Ввести код из Google Authenticator',
        verify_btn: 'Подтвердить',
        resend_btn: 'Отправить код повторно',
        resend_timer: 'Повторная отправка через',
        seconds_label: 'с',
        sending: 'Отправка...',
        checking: 'Проверка...',
        user_id_placeholder: 'ID пользователя в системе',
        telegram_hint_before: 'Сначала напишите боту',
        telegram_hint_after: 'в Telegram /start, затем введите свой chat_id',
        vkteams_hint_before: 'Сначала напишите боту',
        vkteams_hint_after: 'в VK Teams, затем введите свой userId',
        attention: 'Внимание',
    },
    en: {
        login_tab: 'Login',
        register_tab: 'Register',
        login_title: 'Login',
        login_btn: 'Sign In',
        reg_title: 'Register',
        reg_btn: 'Sign Up',
        username_label: 'Username',
        password_label: 'Password',
        confirm_label: 'Confirm Password',
        attach_title: 'Attach Messengers',
        select_method: 'Choose 2FA Method',
        select_method_desc: 'Choose how to receive one-time codes',
        send_code: 'Send Verification Code',
        verify: 'Verify',
        continue: 'Continue →',
        back: '← Back to Settings',
        back_method: '← Other Method',
        logout: 'Sign Out',
        email: 'Email',
        setup_totp: 'Setup TOTP',
        disable_totp: 'Disable TOTP',
        totp_setup_title: 'Google Authenticator',
        totp_login_title: 'Enter code from app',
        totp_login_desc: 'Open Google Authenticator and enter the 6-digit code',
        totp_verify_btn: 'Confirm and Activate',
        otp_title: 'Enter Code',
        otp_desc: 'Code sent to the selected messenger',
        otp_label: '6-digit verification code',
        otp_verify_btn: 'Verify',
        resend: 'Resend Code',
        status: 'Status',
        close: 'Close',
        system_status: 'System Status',
        success_title: 'Access Granted',
        success_desc: 'Two-factor authentication successful',
        session_active: 'Session Active',
        session_hint: 'You can close this window',
        attach_btn: 'Attach Messenger',
        totp_qr_hint: 'Scan the QR code with Google Authenticator',
        totp_code_label: 'Code from app',
        attach_placeholder_telegram: '@username or numeric chat_id',
        attach_placeholder_email: 'your@email.com',
        attach_placeholder_default: 'User ID in the messenger',
        attach_hint_email: 'Enter your email to receive codes',
        attach_hint_default: 'Enter your ID in ',
        step1_label: 'Login',
        step2_label: 'Messengers',
        step3_label: 'Confirm',
        logo_subtitle: 'Two-factor authentication via messengers',
        step3_title: 'Confirmation',
        method_label: 'Method',
        info_howto_title: 'How to get ID in messenger?',
        info_telegram: 'enter @username Telegram',
        info_telegram_hint: 'enter @username or chat_id',
        info_vkteams_hint: 'User ID (after first message to the bot)',
        info_email_hint: 'enter your email address',
        info_corp_hint: 'ID in corporate system (requires access)',
        info_noapi_hint: 'no public Bot API — MOCK only',
        setup_totp_btn: 'Setup Google Authenticator',
        send_code_btn: 'Send Verification Code',
        enter_totp_code: 'Enter code from Google Authenticator',
        verify_btn: 'Verify',
        resend_btn: 'Resend Code',
        resend_timer: 'Resend in',
        seconds_label: 's',
        telegram_hint_before: 'First, write to the bot',
        telegram_hint_after: '/start in Telegram, then enter your chat_id',
        vkteams_hint_before: 'First, write to the bot',
        vkteams_hint_after: 'in VK Teams, then enter your userId',
        attention: 'Attention',
    }
};

function _(key) {
    return (i18n[lang] && i18n[lang][key]) || i18n['ru'][key] || key;
}

function esc(s) {
    const d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
}

const _msg = {
    [__('Заполните все поля')]: 'Fill in all fields',
    [__('Пароли не совпадают')]: 'Passwords do not match',
    [__('Пароль должен быть минимум 4 символа')]: 'Password must be at least 4 characters',
    [__('Ошибка регистрации')]: 'Registration error',
    [__('Ошибка соединения с сервером')]: 'Connection error',
    [__('Регистрация успешна!')]: 'Registration successful!',
    [__('Ошибка входа')]: 'Login error',
    'Неверное имя пользователя или пароль': 'Invalid username or password',
    [__('Введите ID пользователя в мессенджере')]: 'Enter user ID in messenger',
    [__('Введите ID пользователя в мессенджере')]: 'Enter user ID in messenger',
    [__('Введите корректный email адрес')]: 'Enter a valid email address',
    [__('Ошибка привязки')]: 'Attach error',
    [__('Ошибка соединения')]: 'Connection error',
    [__('Ошибка при резолвинге @username')]: 'Error resolving @username',
    [__('Не удалось определить chat_id. Напишите боту /start')]: 'Could not resolve chat_id. Send /start to the bot',
    [__('Код отправлен')]: 'Code sent',
    [__('Ошибка отправки')]: 'Send error',
    'Ошибка соединения: ': 'Connection error: ',
    [__('Неверный код')]: 'Invalid code',
    'Неверный код. Осталось попыток: ': 'Invalid code. Attempts remaining: ',
    [__('Аутентификация успешна')]: 'Authentication successful',
    [__('Ошибка проверки кода')]: 'Verification error',
    'Код не найден или истёк': 'Code not found or expired',
    'Превышен лимит запросов': 'Rate limit exceeded',
    [__('TOTP уже настроен')]: 'TOTP already set up',
    [__('TOTP активирован')]: 'TOTP activated',
    [__('Неверный код TOTP')]: 'Invalid TOTP code',
    [__('TOTP отключён')]: 'TOTP disabled',
    [__('TOTP не настроен')]: 'TOTP not set up',
    [__('Не удалось загрузить список мессенджеров')]: 'Failed to load messengers list',
    [__('Привяжите хотя бы один мессенджер для получения кодов')]: 'Attach at least one messenger to receive codes',
    'Ваш chat_id: ': 'Your chat_id: ',
    'Chat_ID: ': 'Chat_ID: ',
    [__('Введите 6 цифр')]: 'Enter 6 digits',
    'Код верный': 'Code is correct',
    'Выберите способ': 'Choose method',
    [__('загрузка...')]: 'loading...',
    '@username или числовой chat_id': '@username or numeric ID',
    'Введите email для получения кодов': 'Enter email to receive codes',
    'Введите ваш ID в ': 'Enter your ID in ',
    'Не удалось загрузить список мессенджеров': 'Failed to load messengers list',
    'Отвязать': 'Detach',
    'Google Authenticator активен': 'Google Authenticator active',
    'Отключить': 'Disable',
    'Введите 6 цифр из приложения': 'Enter 6 digits from the app',
    'Отключить Google Authenticator?': 'Disable Google Authenticator?',
    'Привяжите хотя бы один мессенджер для получения кодов': 'Attach at least one messenger to receive codes',
    'Привязанные:': 'Attached:',
    'Настроить Google Authenticator': 'Setup Google Authenticator',
    'Ввести код из Google Authenticator': 'Enter code from Google Authenticator',
    'Повторная отправка через ': 'Resend in ',
    'с': 's',
    'Проверка...': 'Checking...',
    'Отправка...': 'Sending...',
    'Ошибка настройки TOTP': 'TOTP setup error',
    'Подтвердить': 'Verify',
    'Отправить код подтверждения': 'Send Verification Code',
    'Отправить код повторно': 'Resend Code',
    'Введите логин и пароль': 'Enter username and password',
    'ID пользователя в системе': 'User ID in the system',
    '✓ Код отправлен повторно': '✓ Code resent',
    '✓ TOTP активирован!': '✓ TOTP activated!',
};
function __(ru) { return lang === 'en' ? (_msg[ru] || ru) : ru; }

function setLang(l) {
    lang = l;
    document.documentElement.lang = l;
    applyTranslations();
}

function applyTranslations() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        const val = _(key);
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
            el.placeholder = val;
        } else if (el.tagName === 'LABEL') {
            el.textContent = val;
        } else if (!el.querySelector('*')) {
            el.textContent = val;
        }
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        el.placeholder = _(el.getAttribute('data-i18n-placeholder'));
    });
    if (document.getElementById('attachMessengerType')) onMessengerTypeChange();
    if (document.getElementById('messengerSelect')) on2FAMethodChange();
    if (sessionId) {
        loadTOTPStatus();
        loadAttachedMessengers();
    }
}

function isDigits(s) { return /^\d+$/.test(s); }

function showError(id, msg) {
    const el = document.getElementById(id);
    el.textContent = msg;
    el.className = 'error show';
}
function showSuccess(id, msg) {
    const el = document.getElementById(id);
    el.textContent = msg;
    el.className = 'success show';
}
function hideMsg(id) {
    const el = document.getElementById(id);
    el.className = 'error';
    el.textContent = '';
}

function switchTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    const idx = tab === 'login' ? 0 : 1;
    document.querySelectorAll('.tab')[idx].classList.add('active');
    document.querySelectorAll('.tab-content')[idx].classList.add('active');
    hideMsg('regError');
    hideMsg('regSuccess');
    hideMsg('loginError');
}

async function register() {
    const btn = document.querySelector('#registerTab button');
    const username = document.getElementById('regUsername').value.trim();
    const password = document.getElementById('regPassword').value;
    const confirm = document.getElementById('regPasswordConfirm').value;
    hideMsg('regError');
    hideMsg('regSuccess');
    if (!username || !password) { showError('regError', __('Заполните все поля')); return; }
    if (password !== confirm) { showError('regError', __('Пароли не совпадают')); return; }
    if (password.length < 4) { showError('regError', __('Пароль должен быть минимум 4 символа')); return; }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Проверка...');
    try {
        const resp = await fetch('/api/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('regSuccess', __('Регистрация успешна!'));
            setTimeout(() => { switchTab('login'); document.getElementById('loginUsername').value = username; }, 1500);
        } else {
            showError('regError', __(data.message || '') || __('Ошибка регистрации'));
        }
    } catch(e) { showError('regError', __('Ошибка соединения с сервером')); }
    finally { btn.disabled = false; btn.textContent = _('reg_btn'); }
}

async function login() {
    const btn = document.querySelector('#loginTab button');
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;
    hideMsg('loginError');
    if (!username || !password) { showError('loginError', __('Введите логин и пароль')); return; }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Проверка...');
    try {
        const resp = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            sessionId = data.session_id;
            currentUser = username;
            userId = data.user_id;
            updateUserDisplay();
            document.getElementById('stepIndicator').style.display = 'flex';
            document.getElementById('authCard').style.display = 'none';
            document.getElementById('attachCard').style.display = 'block';
            loadTelegramBotInfo();
            loadVKTeamsBotInfo();
            loadAttachedMessengers();
            loadMessengerModes();
            loadTOTPStatus();
        } else {
            showError('loginError', __(data.message || '') || __('Ошибка входа'));
        }
    } catch(e) { showError('loginError', __('Ошибка соединения с сервером')); }
    finally { btn.disabled = false; btn.textContent = _('login_btn'); }
}

function updateUserDisplay() {
    document.getElementById('currentUser').textContent = currentUser || '';
    document.getElementById('currentUser2').textContent = currentUser || '';
    document.getElementById('currentUser3').textContent = currentUser || '';
    document.getElementById('currentUser4').textContent = currentUser || '';
}

async function loadMessengerModes() {
    try {
        const resp = await fetch('/api/messenger-mode');
        const modes = await resp.json();
        const labels = MESSENGER_NAMES;
        const selects = ['attachMessengerType', 'messengerSelect'];
        for (const selId of selects) {
            const sel = document.getElementById(selId);
            if (!sel) continue;
            for (let i = 0; i < sel.options.length; i++) {
                const opt = sel.options[i];
                const val = opt.value;
                if (val === 'totp') continue;
                const mode = modes[val]?.mode || 'unknown';
                const badge = mode === 'mock' ? ' 🟡 MOCK' : mode === 'real' ? ' 🟢' : mode === 'unreachable' ? ' 🔴' : '';
                opt.textContent = (labels[val] || val) + badge;
            }
        }
    } catch(e) { /* ignore */ }
}

async function loadTelegramBotInfo() {
    try {
        const resp = await fetch('/api/telegram/bot-info');
        const data = await resp.json();
        if (data.status === 'ok' && data.bot_username) {
            document.getElementById('telegramBotInfo').innerHTML =
                _('attention') + ': ' + _('telegram_hint_before') + ' <a href="' + esc(data.bot_link) + '" target="_blank">@' + esc(data.bot_username) + '</a> ' + _('telegram_hint_after');
            document.getElementById('telegramHelp').classList.remove('hidden');
        } else if (data.status === 'mock' || data.status === 'unreachable') {
            document.getElementById('telegramBotInfo').innerHTML = _('telegram_hint_before') + ' @' + esc((data.bot_username || '')) + ' ' + _('telegram_hint_after');
            document.getElementById('telegramHelp').classList.remove('hidden');
        }
    } catch(e) {
        document.getElementById('telegramBotInfo').innerHTML = _('telegram_hint_before') + '... ' + _('telegram_hint_after');
        document.getElementById('telegramHelp').classList.remove('hidden');
    }
    if (document.getElementById('attachMessengerType')) onMessengerTypeChange();
}

async function loadVKTeamsBotInfo() {
    try {
        const resp = await fetch('/api/vkteams/bot-info');
        const data = await resp.json();
        if (data.status === 'ok' && data.bot_username) {
            document.getElementById('vkteamsBotInfo').innerHTML = '<strong>' + _('attention') + ':</strong> ' +
                _('vkteams_hint_before') + ' @' + esc(data.bot_username) + ' ' +
                _('vkteams_hint_after');
            document.getElementById('vkteamsHelp').classList.remove('hidden');
        } else if (data.status === 'mock' || data.status === 'unreachable') {
            document.getElementById('vkteamsBotInfo').innerHTML = '<strong>' + _('attention') + ':</strong> ' +
                _('vkteams_hint_before') + ' @' + esc((data.bot_username || '')) + ' ' + _('vkteams_hint_after');
            document.getElementById('vkteamsHelp').classList.remove('hidden');
        }
    } catch(e) {
        document.getElementById('vkteamsBotInfo').innerHTML = '<strong>' + _('attention') + ':</strong> ' +
            _('vkteams_hint_before') + '... ' + _('vkteams_hint_after');
        document.getElementById('vkteamsHelp').classList.remove('hidden');
    }
    if (document.getElementById('attachMessengerType')) onMessengerTypeChange();
}

function onMessengerTypeChange() {
    const type = document.getElementById('attachMessengerType').value;
    document.getElementById('telegramHelp').classList.toggle('hidden', type !== 'telegram');
    document.getElementById('vkteamsHelp').classList.toggle('hidden', type !== 'vkteams');
    const input = document.getElementById('attachUserId');
    if (type === 'telegram') {
        input.placeholder = __('@username или числовой chat_id');
    } else if (type === 'email') {
        input.placeholder = 'your@email.com';
    } else {
        input.placeholder = __('ID пользователя в системе');
    }
}

async function loadAttachedMessengers() {
    if (!sessionId) return;
    const container = document.getElementById('attachedMessengersContainer');
    try {
        const resp = await fetch('/api/user-messengers?session_id=' + sessionId);
        const data = await resp.json();
        if (data.status === 'success' && data.messengers.length > 0) {
            container.innerHTML = `<div style="margin-bottom:10px;font-size:13px;color:#888;">${__('Привязанные:')}</div>` +
                data.messengers.map(m =>
                    `<span class="messenger-badge">${esc(m.messenger_type)} (${esc(m.messenger_user_id)}) <span class="remove" onclick="removeMessenger('${esc(m.messenger_type)}')" title="${__('Отвязать')}">✕</span></span> `
                ).join('') + '<hr style="margin:12px 0;border:none;border-top:1px solid #eee;">';
        } else {
            container.innerHTML = '<div class="info" style="margin-bottom:12px;">' + __('Привяжите хотя бы один мессенджер для получения кодов') + '</div>';
        }
    } catch(e) {
        container.innerHTML = '<div class="warning">' + __('Не удалось загрузить список мессенджеров') + '</div>';
    }
}

async function removeMessenger(messengerType) {
    if (!confirm(`${__('Отвязать')} ${messengerType}?`)) return;
    try {
        const resp = await fetch('/api/detach-messenger', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, messenger_type: messengerType })
        });
        const data = await resp.json();
        if (data.status === 'success') loadAttachedMessengers();
    } catch(e) {}
}

async function attachMessenger() {
    const btn = document.querySelector('#attachCard > button');
    const messengerType = document.getElementById('attachMessengerType').value;
    let messengerUserId = document.getElementById('attachUserId').value.trim();
    hideMsg('attachError');
    hideMsg('attachSuccess');
    if (!messengerUserId) { showError('attachError', __('Введите ID пользователя в мессенджере')); return; }
    if (messengerType === 'email') {
        if (!messengerUserId.includes('@') || !messengerUserId.includes('.')) {
            showError('attachError', __('Введите корректный email адрес'));
            return;
        }
    }
    if (messengerType === 'telegram' && !isDigits(messengerUserId)) {
        const cleanName = messengerUserId.replace(/^@/, '');
        try {
            const resolveResp = await fetch('/api/telegram/resolve-chat-id', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: cleanName })
            });
            const resolveData = await resolveResp.json();
            if (resolveData.status === 'found' && resolveData.chat_id) {
                messengerUserId = resolveData.chat_id;
            } else {
                showError('attachError', resolveData.hint || __('Не удалось определить chat_id. Напишите боту /start'));
                return;
            }
        } catch(e) {
            showError('attachError', __('Ошибка при резолвинге @username'));
            return;
        }
    }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Отправка...');
    try {
        const resp = await fetch('/api/attach-messenger', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, messenger_type: messengerType, messenger_user_id: messengerUserId })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('attachSuccess', '✓ ' + data.message);
            document.getElementById('attachUserId').value = '';
            loadAttachedMessengers();
        } else {
            showError('attachError', __(data.message || '') || __('Ошибка привязки'));
        }
    } catch(e) { showError('attachError', __('Ошибка соединения')); }
    finally { btn.disabled = false; btn.textContent = _('attach_btn'); }
}

function continueTo2FA() {
    document.getElementById('attachCard').style.display = 'none';
    document.getElementById('messengerCard').style.display = 'block';
    updateStep(1);
}

function backToAttach() {
    document.getElementById('messengerCard').style.display = 'none';
    document.getElementById('attachCard').style.display = 'block';
    resetStep(2);
    loadAttachedMessengers();
    loadTOTPStatus();
}



function startResendTimer() {
    const btn = document.getElementById('resendBtn');
    let seconds = 30;
    btn.disabled = true;
    btn.textContent = __('Повторная отправка через ') + seconds + __('с');
    if (otpResendTimer) clearInterval(otpResendTimer);
    otpResendTimer = setInterval(() => {
        seconds--;
        if (seconds <= 0) {
            clearInterval(otpResendTimer);
            btn.disabled = false;
            btn.textContent = __('Отправить код повторно');
        } else {
            btn.textContent = __('Повторная отправка через ') + seconds + __('с');
        }
    }, 1000);
}

async function resendOTP() {
    const btn = document.getElementById('resendBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Отправка...');
    hideMsg('verifyError');
    hideMsg('verifySuccess');
    try {
        const resp = await fetch('/api/send-otp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, messenger_id: messengerTypeForOTP })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('verifySuccess', __('✓ Код отправлен повторно'));
            startResendTimer();
        } else {
            showError('verifyError', __(data.message || '') || __('Ошибка отправки'));
        }
    } catch(e) { showError('verifyError', __('Ошибка соединения')); }
    finally { btn.innerHTML = __('Отправить код повторно'); btn.disabled = false; }
}

async function verifyOTP() {
    const otp = document.getElementById('otpCode').value.trim();
    const btn = document.getElementById('verifyBtn');
    hideMsg('verifyError');
    hideMsg('verifySuccess');
    if (!/^\d{6}$/.test(otp)) { showError('verifyError', __('Введите 6 цифр')); return; }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Проверка...');
    try {
        const resp = await fetch('/api/verify-otp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, otp_code: otp, messenger_type: messengerTypeForOTP })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('verifySuccess', '✓ ' + data.message);
            setTimeout(() => {
                document.getElementById('otpCard').style.display = 'none';
                document.getElementById('successCard').style.display = 'block';
                updateStep(3);
            }, 500);
        } else {
            showError('verifyError', __(data.message || '') || __('Неверный код'));
            document.getElementById('otpCode').value = '';
            document.getElementById('otpCode').focus();
        }
    } catch(e) { showError('verifyError', __('Ошибка соединения')); }
    finally { btn.disabled = false; btn.textContent = __('Подтвердить'); }
}

function backToMessenger() {
    document.getElementById('otpCard').style.display = 'none';
    document.getElementById('messengerCard').style.display = 'block';
    resetStep(3);
    document.getElementById('otpCode').value = '';
    hideMsg('verifyError');
    hideMsg('verifySuccess');
    if (otpResendTimer) clearInterval(otpResendTimer);
}

function updateStep(step) {
    for (let i = 1; i <= step; i++) {
        const el = document.getElementById('step' + i);
        el.classList.add('completed');
        el.classList.remove('active');
    }
    if (step < 3) document.getElementById('step' + (step + 1)).classList.add('active');
}

function resetStep(fromStep) {
    for (let i = fromStep; i <= 3; i++) {
        const el = document.getElementById('step' + i);
        el.classList.remove('completed', 'active');
    }
    document.getElementById('step' + (fromStep - 1)).classList.add('active');
}

async function showSystemStatus() {
    const card = document.getElementById('statusCard');
    const grid = document.getElementById('systemStatusGrid');
    card.style.display = 'block';
    grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;padding:10px;"><span class="spinner" style="border-top-color:#667eea;"></span> ' + __('Проверка...') + '</div>';
    try {
        const resp = await fetch('/api/system-status');
        const data = await resp.json();
        grid.innerHTML = Object.entries(data).map(([name, status]) =>
            `<div class="item">
                <span class="status-dot ${status.status === 'healthy' ? 'green' : 'red'}"></span>
                <span>${esc(name)}</span>
                <span style="margin-left:auto;font-size:11px;color:#888;">${esc(status.status)}${status.mode ? ' ('+esc(status.mode)+')' : ''}</span>
            </div>`
        ).join('');
    } catch(e) {
        grid.innerHTML = '<div class="error show" style="grid-column:1/-1;">Ошибка получения статуса</div>';
    }
}

function hideSystemStatus() {
    document.getElementById('statusCard').style.display = 'none';
}

async function logout() {
    if (sessionId) { try { await fetch('/api/logout/' + sessionId); } catch(e) {} }
    sessionId = null;
    currentUser = null;
    ['successCard','authCard','attachCard','messengerCard','otpCard','totpCard','statusCard'].forEach(id => {
        document.getElementById(id).style.display = id === 'authCard' ? 'block' : 'none';
    });
    document.getElementById('stepIndicator').style.display = 'none';
    for (let i = 1; i <= 3; i++) {
        document.getElementById('step' + i).className = 'step';
        if (i === 1) document.getElementById('step' + i).classList.add('active');
    }
    document.getElementById('loginUsername').value = '';
    document.getElementById('loginPassword').value = '';
    document.getElementById('otpCode').value = '';
    document.getElementById('totpLoginCode').value = '';
    hideMsg('loginError');
    hideMsg('verifyError');
    hideMsg('verifySuccess');
}

// ---------- TOTP (Google Authenticator) ----------

// Загружает статус TOTP и показывает кнопку настройки/отключения
async function loadTOTPStatus() {
    const container = document.getElementById('totpStatus');
    const setupArea = document.getElementById('totpSetupArea');
    try {
        const resp = await fetch('/api/totp/status?session_id=' + sessionId);
        const data = await resp.json();
        if (data.active) {
            container.innerHTML = '<div class="messenger-badge" style="background:#e8f8f0;border-color:#a5d6a7;">✓ ' + __('Google Authenticator активен') + ' <span class="remove" onclick="disableTOTP()" title="' + __('Отключить') + '">✕</span></div>';
            setupArea.classList.add('hidden');
        } else {
            container.innerHTML = '<button class="btn-outline btn-sm" onclick="setupTOTP()">' + __('Настроить Google Authenticator') + '</button>';
        }
    } catch(e) {
        container.innerHTML = '';
    }
}

// Генерация секрета и показ QR-кода
async function setupTOTP() {
    const container = document.getElementById('totpStatus');
    const setupArea = document.getElementById('totpSetupArea');
    hideMsg('totpError');
    hideMsg('totpSuccess');
    try {
        const resp = await fetch('/api/totp/setup?session_id=' + sessionId);
        const data = await resp.json();
        if (data.status === 'success') {
            document.getElementById('totpQrContainer').innerHTML = '<img src="data:image/png;base64,' + esc(data.qr_code) + '" alt="QR Code">';
            setupArea.classList.remove('hidden');
            container.innerHTML = '';
        } else {
            showError('totpError', __(data.message || '') || __('Ошибка настройки TOTP'));
        }
    } catch(e) {
        showError('totpError', __('Ошибка соединения'));
    }
}

// Подтверждение TOTP после сканирования QR
async function verifyTOTPSetup() {
    const code = document.getElementById('totpCode').value.trim();
    hideMsg('totpError');
    hideMsg('totpSuccess');
    if (!/^\d{6}$/.test(code)) { showError('totpError', __('Введите 6 цифр из приложения')); return; }
    try {
        const resp = await fetch('/api/totp/verify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, code: code })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('totpSuccess', __('✓ TOTP активирован!'));
            document.getElementById('totpCode').value = '';
            loadTOTPStatus();
        } else {
            showError('totpError', __(data.message || '') || __('Неверный код'));
        }
    } catch(e) { showError('totpError', __('Ошибка соединения')); }
}

// Отключение TOTP
async function disableTOTP() {
    if (!confirm(__('Отключить Google Authenticator?'))) return;
    try {
        await fetch('/api/totp/disable', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId })
        });
        loadTOTPStatus();
    } catch(e) {}
}

// Обработчик смены метода 2FA
function on2FAMethodChange() {
    const method = document.getElementById('messengerSelect').value;
    const btn = document.getElementById('sendOtpBtn');
    if (method === 'totp') {
        btn.textContent = __('Ввести код из Google Authenticator');
    } else {
        btn.textContent = __('Отправить код подтверждения');
    }
}

// Обработка выбора TOTP на шаге 2FA
async function sendOTP() {
    const method = document.getElementById('messengerSelect').value;

    // Если выбран TOTP — сразу показываем поле ввода кода
    if (method === 'totp') {
        document.getElementById('messengerCard').style.display = 'none';
        document.getElementById('totpCard').style.display = 'block';
        document.getElementById('totpLoginCode').value = '';
        document.getElementById('totpLoginCode').focus();
        hideMsg('totpLoginError');
        hideMsg('totpLoginSuccess');
        updateStep(2);
        return;
    }

    const btn = document.getElementById('sendOtpBtn');
    hideMsg('otpError');
    hideMsg('otpSuccess');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Отправка...');
    try {
        const resp = await fetch('/api/send-otp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, messenger_id: method })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            messengerTypeForOTP = method;
            document.getElementById('otpMessengerName').textContent = '📱 ' + (MESSENGER_NAMES[method] || method);
            document.getElementById('messengerCard').style.display = 'none';
            document.getElementById('otpCard').style.display = 'block';
            updateStep(2);
            document.getElementById('otpCode').value = '';
            document.getElementById('otpCode').focus();
            hideMsg('verifyError');
            hideMsg('verifySuccess');
            startResendTimer();
        } else {
            showError('otpError', __(data.message || '') || __('Ошибка отправки'));
        }
    } catch(e) { showError('otpError', __('Ошибка соединения: ') + e.message); }
    finally { btn.disabled = false; btn.textContent = __('Отправить код подтверждения'); }
}

// Верификация TOTP-кода при логине
async function verifyTOTPLogin() {
    const code = document.getElementById('totpLoginCode').value.trim();
    const btn = document.getElementById('totpLoginBtn');
    hideMsg('totpLoginError');
    hideMsg('totpLoginSuccess');
    if (!/^\d{6}$/.test(code)) { showError('totpLoginError', __('Введите 6 цифр')); return; }
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + __('Проверка...');
    try {
        const resp = await fetch('/api/totp/login-verify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId, code: code })
        });
        const data = await resp.json();
        if (data.status === 'success') {
            showSuccess('totpLoginSuccess', '✓ ' + data.message);
            setTimeout(() => {
                document.getElementById('totpCard').style.display = 'none';
                document.getElementById('successCard').style.display = 'block';
                updateStep(3);
            }, 500);
        } else {
            showError('totpLoginError', __(data.message || '') || __('Неверный код'));
            document.getElementById('totpLoginCode').value = '';
            document.getElementById('totpLoginCode').focus();
        }
    } catch(e) { showError('totpLoginError', __('Ошибка соединения')); }
    finally { btn.disabled = false; btn.textContent = __('Подтвердить'); }
}

// Возврат из TOTP-карточки в выбор метода
function backToMessengerFromTOTP() {
    document.getElementById('totpCard').style.display = 'none';
    document.getElementById('messengerCard').style.display = 'block';
    resetStep(3);
    document.getElementById('totpLoginCode').value = '';
    hideMsg('totpLoginError');
    hideMsg('totpLoginSuccess');
}

// Хелперы скрыты по умолчанию, показываются после загрузки bot-info
