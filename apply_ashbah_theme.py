from pathlib import Path

ROOT = Path(__file__).resolve().parent

FILES = {
    "ashbah/templates/ashbah/base.html": r'''{% load static %}
<!doctype html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#10101b">
    <title>{% block title %}اشباح{% endblock %}</title>
    <script>
        (function () {
            try {
                var saved = localStorage.getItem("ashbah-theme");
                document.documentElement.dataset.theme = saved || "dark";
            } catch (e) {
                document.documentElement.dataset.theme = "dark";
            }
        })();
    </script>
    <link rel="stylesheet" href="{% static 'ashbah/css/ashbah.css' %}">
    <script src="{% static 'ashbah/js/ashbah.js' %}" defer></script>
</head>
<body>
<div class="ambient ambient-one" aria-hidden="true"></div>
<div class="ambient ambient-two" aria-hidden="true"></div>
<div class="shell">
    <header class="topbar">
        <a class="brand" href="{% url 'ashbah:home' %}" aria-label="صفحه اصلی اشباح">
            <span class="brand-mark"><span>ا</span><i class="brand-spark">✦</i></span>
            <span class="brand-copy"><b>اشباح</b><small>پایگاه مأموریت‌های گروه</small></span>
        </a>
        <div class="topbar-actions">
            <nav class="main-nav">
                {% if request.session.ashbah_manager_id %}
                    <a href="{% url 'ashbah:manager_dashboard' %}">داشبورد مدیریت</a>
                    <a href="{% url 'ashbah:task_create' %}">مأموریت تازه</a>
                    <form method="post" action="{% url 'ashbah:manager_logout' %}">{% csrf_token %}<button class="nav-logout" type="submit">خروج</button></form>
                {% elif request.session.ashbah_member_id %}
                    <a href="{% url 'ashbah:member_dashboard' %}">مأموریت‌های من</a>
                    <form method="post" action="{% url 'ashbah:member_logout' %}">{% csrf_token %}<button class="nav-logout" type="submit">خروج</button></form>
                {% else %}
                    <a href="{% url 'ashbah:member_login' %}">ورود اعضا</a>
                    <a href="{% url 'ashbah:manager_login' %}">ورود مدیریت</a>
                {% endif %}
            </nav>
            <button class="theme-toggle" id="theme-toggle" type="button" aria-label="تغییر پوسته" aria-pressed="false">
                <span class="theme-icon theme-sun" aria-hidden="true">☀</span>
                <span class="theme-icon theme-moon" aria-hidden="true">☾</span>
                <span class="theme-label">تم روشن</span>
            </button>
        </div>
    </header>

    <main id="main-content">
        {% if messages %}
            <div class="messages" aria-live="polite">
                {% for message in messages %}<div class="message {{ message.tags }} reveal"><span class="message-dot"></span>{{ message }}</div>{% endfor %}
            </div>
        {% endif %}
        {% block content %}{% endblock %}
    </main>

    <footer class="footer">
        <div class="footer-brand"><span class="footer-ghost" aria-hidden="true">👻</span><span><b>اشباح</b><small>با قدم‌های کوچک، کارهای بزرگ</small></span></div>
        <span class="footer-stamp">PRIVATE GROUP SPACE <i>✦</i></span>
    </footer>
</div>
<div class="toast-ghost" id="toast-ghost" aria-hidden="true">👻</div>
</body>
</html>
''',
    "ashbah/templates/ashbah/home.html": r'''{% extends "ashbah/base.html" %}
{% block title %}اشباح | فضای اختصاصی گروه{% endblock %}
{% block content %}
<section class="home-hero reveal">
    <div class="hero-orbit orbit-a" aria-hidden="true"></div><div class="hero-orbit orbit-b" aria-hidden="true"></div>
    <div class="hero-copy-wrap">
        <div class="eyebrow"><span class="live-dot"></span> PRIVATE GROUP PLATFORM <span class="eyebrow-fa">· فضای اختصاصی گروه</span></div>
        <div class="hero-mascot" aria-label="روح کوچولوی اشباح"><span class="mascot-face">•ᴗ•</span><i class="mascot-arm">⌁</i><span class="mascot-shadow"></span></div>
        <h1>به قلمرو <span>اشباح</span> خوش اومدی!</h1>
        <p class="hero-lead">اینجا قرار نیست فقط کارها رو تیک بزنیم؛ قراره هر روز یه قدم جلوتر بریم، مأموریت بگیریم و پیشرفتمون رو ثبت کنیم.</p>
        <div class="hero-actions">
            <a class="btn btn-primary btn-large" href="{% url 'ashbah:member_login' %}"><span>ورود اعضا</span><b>←</b></a>
            <a class="btn btn-soft btn-large" href="{% url 'ashbah:manager_login' %}"><span>ورود مدیریت</span><span class="btn-spark">✦</span></a>
        </div>
        <div class="hero-footnote"><span>🔒</span> ورود فقط برای اعضایی که مدیر گروه حسابشان را ساخته فعال است.</div>
    </div>
    <div class="hero-side-note note-left">امروزت رو بساز <b>✦</b></div>
    <div class="hero-side-note note-right">مأموریت در راهه! <b>👀</b></div>
</section>

<section class="intro-strip reveal">
    <div><span class="strip-icon">⚡</span><span><b>هر روز یک حرکت</b><small>حتی کوچک، اما رو به جلو</small></span></div>
    <div><span class="strip-icon">🎯</span><span><b>مأموریت‌های مخصوص تو</b><small>برنامه‌ریزی‌شده توسط مدیر گروه</small></span></div>
    <div><span class="strip-icon">🏁</span><span><b>پیشرفت قابل پیگیری</b><small>تلاش‌هات اینجا گم نمی‌شن</small></span></div>
</section>

<section class="section-heading reveal"><div><span class="section-kicker">HOW IT WORKS</span><h2>اینجا چه خبره؟</h2></div><p>سه قدم ساده برای به جریان انداختن روزهات.</p></section>
<section class="feature-grid">
    <article class="feature-card reveal"><span class="feature-number">01</span><span class="feature-emoji">🧭</span><h3>مسیر شخصی تو</h3><p>هر عضو حساب و فضای اختصاصی خودش رو داره؛ بدون شلوغی و حواس‌پرتی.</p><span class="feature-bottom">مسیرت، مال خودته <b>↗</b></span></article>
    <article class="feature-card reveal"><span class="feature-number">02</span><span class="feature-emoji">📝</span><h3>مأموریت‌های روزانه</h3><p>تسک‌ها می‌تونن چک‌لیستی باشن یا ازت بخوان فکر کنی و چیزی بنویسی.</p><span class="feature-bottom">وقت عمله <b>↗</b></span></article>
    <article class="feature-card reveal"><span class="feature-number">03</span><span class="feature-emoji">🚀</span><h3>رشد و بازخورد</h3><p>فعالیتت رو می‌فرستی، مدیر بررسی می‌کنه و بازخوردش رو همین‌جا می‌بینی.</p><span class="feature-bottom">هر قدم حسابه <b>↗</b></span></article>
</section>
<section class="bottom-callout reveal"><span class="callout-ghost">👻</span><div><b>روحیه‌ات رو حفظ کن؛ حتی روح‌ها هم استراحت می‌کنن!</b><small>قرار نیست هر روز عالی باشه؛ مهم اینه دوباره شروع کنی.</small></div><span class="callout-stars">✦ ✧ ✦</span></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/manager_login.html": r'''{% extends "ashbah/base.html" %}
{% block title %}ورود مدیریت | اشباح{% endblock %}
{% block content %}
<section class="auth-layout reveal">
    <div class="auth-story"><span class="section-kicker">CONTROL ROOM / 01</span><div class="auth-mascot manager-mascot">🕵️</div><h1>اتاق فرمان<br><span>اشباح</span></h1><p>اعضا، مأموریت‌ها و روند انجام فعالیت‌ها رو از اینجا مدیریت کن. همه‌چیز تحت کنترله... تقریباً! 👀</p><div class="story-chip">✦ دسترسی مخصوص مدیر گروه</div></div>
    <div class="auth-card"><div class="auth-card-top"><span class="auth-icon">🔐</span><span class="section-kicker">MANAGER ACCESS</span></div><h2>ورود مدیر</h2><p class="muted">اطلاعات حساب مدیریت رو وارد کن.</p>
        <form method="post" class="form-stack">{% csrf_token %}
            <label>نام کاربری<input type="text" name="username" autocomplete="username" placeholder="نام کاربری مدیر" required autofocus></label>
            <label>رمز عبور<input type="password" name="password" autocomplete="current-password" placeholder="رمز عبور" required></label>
            <button class="btn btn-primary btn-full" type="submit">ورود به اتاق فرمان <span>←</span></button>
        </form><a class="back-link" href="{% url 'ashbah:home' %}">← برگشت به صفحه اصلی</a><div class="card-wink">قول می‌دیم اینجا خبری از جلسه‌ی طولانی نیست! ☕</div>
    </div>
</section>
{% endblock %}
''',
    "ashbah/templates/ashbah/member_login.html": r'''{% extends "ashbah/base.html" %}
{% block title %}ورود اعضا | اشباح{% endblock %}
{% block content %}
<section class="auth-layout reveal">
    <div class="auth-story"><span class="section-kicker">MEMBER AREA / 02</span><div class="auth-mascot member-mascot">👻</div><h1>مأموریت بعدی<br><span>منتظر توئه!</span></h1><p>وارد فضای شخصیت شو، مأموریت‌هات رو ببین و یکی‌یکی از پسشون بربیـا.</p><div class="story-chip">🎮 سطح بعدی با تلاش باز می‌شه</div></div>
    <div class="auth-card"><div class="auth-card-top"><span class="auth-icon">✨</span><span class="section-kicker">MEMBER ACCESS</span></div><h2>ورود عضو</h2><p class="muted">نام کاربری و رمزی که مدیر گروه بهت داده رو وارد کن.</p>
        <form method="post" class="form-stack">{% csrf_token %}
            <label>نام کاربری<input type="text" name="username" autocomplete="username" placeholder="نام کاربری تو" required autofocus></label>
            <label>رمز عبور<input type="password" name="password" autocomplete="current-password" placeholder="رمز عبور" required></label>
            <button class="btn btn-primary btn-full" type="submit">ورود به پنل من <span>←</span></button>
        </form><a class="back-link" href="{% url 'ashbah:home' %}">← برگشت به صفحه اصلی</a><div class="card-wink">اگه روح دیدی، نترس؛ احتمالاً هم‌تیمیه! 👀</div>
    </div>
</section>
{% endblock %}
''',
    "ashbah/templates/ashbah/manager_dashboard.html": r'''{% extends "ashbah/base.html" %}
{% block title %}داشبورد مدیریت | اشباح{% endblock %}
{% block content %}
<section class="dashboard-heading reveal"><div><span class="section-kicker">MANAGEMENT OVERVIEW</span><h1>خوش برگشتی، <span>{{ manager.display_name }}</span>! 👋</h1><p>اتاق فرمان آماده‌ست؛ ببین اعضا تو چه مرحله‌ای هستن.</p></div><a class="btn btn-primary btn-large" href="{% url 'ashbah:task_create' %}"><span>تعریف مأموریت جدید</span><b>＋</b></a></section>
<section class="stats-grid stats-four">
    <article class="stat-card reveal"><span class="stat-icon stat-violet">👥</span><small>اعضای کل</small><strong>{{ member_count }}</strong><em>همه اعضای ثبت‌شده</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-green">🟢</span><small>اعضای فعال</small><strong>{{ active_member_count }}</strong><em>حساب‌های فعال</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-blue">🎯</span><small>کل مأموریت‌ها</small><strong>{{ task_count }}</strong><em>تسک‌های تعریف‌شده</em></article>
    <article class="stat-card stat-highlight reveal"><span class="stat-icon stat-orange">📨</span><small>در انتظار بررسی</small><strong>{{ submitted_count }}</strong><em>منتظر نگاه تیزبین تو!</em></article>
</section>
<section class="content-card reveal"><div class="content-card-head"><div><span class="section-kicker">YOUR CREW</span><h2>اعضای گروه <span class="heading-count">{{ member_count }}</span></h2></div><a class="btn btn-soft btn-small" href="{% url 'ashbah:member_create' %}">＋ افزودن عضو</a></div>
    <div class="member-list">
    {% for member in members %}<div class="member-row"><div class="member-avatar">{{ member.full_name|slice:":1" }}</div><div class="member-main"><b>{{ member.full_name }}</b><small>@{{ member.username }} <i>·</i> {{ member.tasks.count }} مأموریت</small></div><span class="status-pill {% if member.is_active %}status-active{% else %}status-inactive{% endif %}">{% if member.is_active %}فعال{% else %}غیرفعال{% endif %}</span><form method="post" action="{% url 'ashbah:member_toggle' member.id %}">{% csrf_token %}<button class="text-action" type="submit">{% if member.is_active %}غیرفعال‌سازی{% else %}فعال‌سازی{% endif %}</button></form></div>
    {% empty %}<div class="empty-state"><span class="empty-emoji">🦇</span><h3>هنوز کسی به گروه اضافه نشده!</h3><p>اولین عضو رو اضافه کن تا ماجرا شروع بشه.</p><a class="btn btn-primary" href="{% url 'ashbah:member_create' %}">ساخت اولین عضو</a></div>{% endfor %}
    </div>
</section>
<section class="content-card reveal"><div class="content-card-head"><div><span class="section-kicker">LATEST MISSIONS</span><h2>آخرین مأموریت‌ها</h2></div><a class="text-link" href="{% url 'ashbah:task_create' %}">ساخت مأموریت تازه ←</a></div>
    <div class="task-list">
    {% for task in tasks %}<a class="task-row" href="{% url 'ashbah:manager_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{{ task.member.full_name }} <i>·</i> {% if task.due_date %}مهلت {{ task.due_date|date:"Y/m/d" }}{% else %}بدون مهلت{% endif %}</small></span><span class="status-pill task-status">{{ task.submission.get_status_display }}</span><span class="row-arrow">←</span></a>
    {% empty %}<div class="empty-inline">فعلاً مأموریتی اینجا نیست. یه مأموریت خفن تعریف کن! 🚀</div>{% endfor %}
    </div>
</section>
{% endblock %}
''',
    "ashbah/templates/ashbah/member_create.html": r'''{% extends "ashbah/base.html" %}
{% block title %}افزودن عضو | اشباح{% endblock %}
{% block content %}
<section class="form-page reveal"><a class="back-link" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="form-card"><div class="form-card-heading"><span class="form-emoji">🧑‍🚀</span><div><span class="section-kicker">NEW MEMBER</span><h1>یک عضو تازه به گروه اضافه کن</h1><p>حساب عضو رو بساز؛ بقیه مسیر با خودش!</p></div></div>
<form method="post" class="form-stack">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% if field.help_text %}<small class="field-help">{{ field.help_text }}</small>{% endif %}{% for error in field.errors %}<small class="field-error">{{ error }}</small>{% endfor %}</label>{% endfor %}{% if form.non_field_errors %}<div class="field-error">{{ form.non_field_errors }}</div>{% endif %}<div class="notice-box"><span>🔐</span><p>رمز اولیه هش‌شده ذخیره می‌شه و عضو در اولین ورود باید رمز شخصی خودش رو انتخاب کنه.</p></div><button class="btn btn-primary btn-full" type="submit">ساخت حساب عضو <span>✦</span></button></form></div></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/task_form.html": r'''{% extends "ashbah/base.html" %}
{% block title %}تعریف مأموریت | اشباح{% endblock %}
{% block content %}
<section class="form-page reveal"><a class="back-link" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="form-card"><div class="form-card-heading"><span class="form-emoji">🎯</span><div><span class="section-kicker">NEW MISSION</span><h1>طراحی یک مأموریت تازه</h1><p>برای یکی از اعضا مأموریت تعریف کن و نوع پاسخ رو مشخص کن.</p></div></div>
<form method="post" class="form-stack">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% if field.help_text %}<small class="field-help">{{ field.help_text }}</small>{% endif %}{% for error in field.errors %}<small class="field-error">{{ error }}</small>{% endfor %}</label>{% endfor %}{% if form.non_field_errors %}<div class="field-error">{{ form.non_field_errors }}</div>{% endif %}<div class="notice-box"><span>💡</span><p>تسک تیک‌دار با یک دکمه برای مربی ارسال می‌شه؛ تسک متنی هم بعد از نوشتن پاسخ قابل ارساله.</p></div><button class="btn btn-primary btn-full" type="submit">ثبت و ارسال مأموریت <span>🚀</span></button></form></div></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/member_dashboard.html": r'''{% extends "ashbah/base.html" %}
{% block title %}پنل من | اشباح{% endblock %}
{% block content %}
<section class="dashboard-heading reveal"><div><span class="section-kicker">YOUR PRIVATE SPACE</span><h1>سلام {{ member.full_name }}! <span class="wave">👋</span></h1><p>مأموریت‌هات اینجان؛ یکی‌یکی انجامشون بده و جلو برو.</p></div><span class="username-chip">@{{ member.username }}</span></section>
<section class="stats-grid stats-three"><article class="stat-card reveal"><span class="stat-icon stat-violet">📚</span><small>همه مأموریت‌ها</small><strong>{{ total_tasks }}</strong><em>تعداد کل تسک‌ها</em></article><article class="stat-card reveal"><span class="stat-icon stat-orange">⏳</span><small>نیازمند پیگیری</small><strong>{{ pending_tasks }}</strong><em>در حال انجام یا اصلاح</em></article><article class="stat-card reveal"><span class="stat-icon stat-green">🏆</span><small>تأییدشده</small><strong>{{ completed_tasks }}</strong><em>آفرین! ادامه بده</em></article></section>
<section class="content-card reveal"><div class="content-card-head"><div><span class="section-kicker">YOUR MISSIONS</span><h2>مأموریت‌های من</h2></div><span class="heading-hint">هر تیک، یک قدم جلوتر ✨</span></div><div class="task-list">
{% for task in tasks %}<a class="task-row" href="{% url 'ashbah:member_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{% if task.task_type == 'checklist' %}چک‌لیستی{% else %}پاسخ متنی{% endif %} <i>·</i> {% if task.due_date %}مهلت {{ task.due_date|date:"Y/m/d" }}{% else %}بدون مهلت{% endif %}</small></span><span class="status-pill task-status">{{ task.submission.get_status_display }}</span><span class="row-arrow">←</span></a>
{% empty %}<div class="empty-state"><span class="empty-emoji">🛸</span><h3>فعلاً مأموریتی نداری!</h3><p>یه نفس تازه کن؛ به محض اینکه مأموریت جدیدی برسه اینجا ظاهر می‌شه.</p></div>{% endfor %}
</div></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/member_task_detail.html": r'''{% extends "ashbah/base.html" %}
{% block title %}{{ task.title }} | اشباح{% endblock %}
{% block content %}
<section class="form-page task-page reveal"><a class="back-link" href="{% url 'ashbah:member_dashboard' %}">← بازگشت به مأموریت‌ها</a><div class="form-card task-card">
    <div class="task-hero-line"><span class="task-hero-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><div><span class="section-kicker">{% if task.task_type == 'checklist' %}CHECKLIST MISSION{% else %}WRITTEN MISSION{% endif %}</span><h1>{{ task.title }}</h1></div></div>
    {% if task.description %}<p class="task-description">{{ task.description|linebreaksbr }}</p>{% endif %}
    <div class="task-meta"><span class="status-pill task-status">{{ submission.get_status_display }}</span>{% if task.due_date %}<span>📅 مهلت: {{ task.due_date|date:"Y/m/d" }}</span>{% endif %}</div>
    {% if submission.review_note %}<div class="notice-box"><span>💬</span><p><b>یادداشت مربی:</b><br>{{ submission.review_note|linebreaksbr }}</p></div>{% endif %}
    {% if task.task_type == 'checklist' %}
        <form method="post" class="form-stack checklist-form" data-checklist-form>{% csrf_token %}
            <div class="checklist-top"><div><b>چک‌لیست مأموریت</b><small>موارد رو انجام بده و تیک بزن.</small></div><span class="check-progress-label" data-progress-label>۰ از {{ task.items.count }}</span></div>
            <div class="progress-track"><span data-progress-bar></span></div>
            <div class="checks-list">
                {% for item in task.items.all %}<label class="check-row {% if item.id in completed_ids %}is-checked{% endif %}"><input type="checkbox" name="checked_items" value="{{ item.id }}" {% if item.id in completed_ids %}checked{% endif %} {% if is_locked %}disabled{% endif %}><span class="fake-check"><b>✓</b></span><span class="check-copy">{{ item.title }}</span><span class="check-done">انجام شد!</span></label>{% endfor %}
            </div>
            <div class="checklist-cheer" data-checklist-cheer aria-live="polite">👻 روح کوچولوی اشباح منتظر تیک‌های توئه!</div>
            {% if is_locked %}<div class="notice-box success-box"><span>📨</span><p>این مأموریت برای مربی ارسال شده و منتظر بررسیه.</p></div>{% else %}<button class="btn btn-primary btn-full submit-mission" type="submit">ارسال برای مربی <span>🚀</span></button>{% endif %}
        </form>
    {% else %}
        <form method="post" class="form-stack">{% csrf_token %}<label class="answer-label">پاسخ تو<textarea name="written_answer" rows="9" placeholder="اینجا با خیال راحت بنویس..." {% if is_locked %}readonly{% endif %}>{{ submission.written_answer }}</textarea></label>{% if is_locked %}<div class="notice-box success-box"><span>📨</span><p>پاسخت ارسال شده و منتظر بررسی مربیه.</p></div>{% else %}<button class="btn btn-primary btn-full submit-mission" type="submit">ارسال پاسخ برای مربی <span>📨</span></button>{% endif %}</form>
    {% endif %}
</div></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/manager_task_detail.html": r'''{% extends "ashbah/base.html" %}
{% block title %}بررسی مأموریت | اشباح{% endblock %}
{% block content %}
<section class="form-page task-page reveal"><a class="back-link" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="form-card task-card">
    <div class="task-hero-line"><span class="task-hero-icon">🧐</span><div><span class="section-kicker">MISSION REVIEW</span><h1>{{ task.title }}</h1><p class="muted">عضو: {{ task.member.full_name }} <i>·</i> @{{ task.member.username }}</p></div></div>
    {% if task.description %}<p class="task-description">{{ task.description|linebreaksbr }}</p>{% endif %}
    <div class="task-meta"><span class="status-pill task-status">{{ submission.get_status_display }}</span>{% if task.due_date %}<span>📅 مهلت: {{ task.due_date|date:"Y/m/d" }}</span>{% endif %}</div>
    {% if task.task_type == 'checklist' %}<div class="review-checks"><div class="checklist-top"><div><b>وضعیت چک‌لیست</b><small>مواردی که عضو تیک زده مشخص‌اند.</small></div></div>{% for item in task.items.all %}<div class="review-check-row {% if item.id in completed_ids %}is-done{% endif %}"><span class="fake-check"><b>✓</b></span><span>{{ item.title }}</span><small>{% if item.id in completed_ids %}انجام شده{% else %}انجام نشده{% endif %}</small></div>{% endfor %}</div>
    {% else %}<div class="answer-review"><span class="section-kicker">MEMBER ANSWER</span><div>{{ submission.written_answer|default:"هنوز پاسخی ارسال نشده است."|linebreaksbr }}</div></div>{% endif %}
    {% if submission.review_note %}<div class="notice-box"><span>💬</span><p><b>یادداشت قبلی:</b><br>{{ submission.review_note|linebreaksbr }}</p></div>{% endif %}
    {% if submission.status == 'submitted' %}<form method="post" class="form-stack review-form">{% csrf_token %}<label>یادداشت برای عضو (اختیاری)<textarea name="review_note" rows="4" placeholder="یک بازخورد کوتاه و مفید بنویس..."></textarea></label><div class="review-actions"><button class="btn btn-primary" type="submit" name="action" value="approve">تأیید مأموریت <span>✓</span></button><button class="btn btn-danger" type="submit" name="action" value="revision">درخواست اصلاح <span>↻</span></button></div></form>{% else %}<div class="notice-box"><span>ℹ️</span><p>وضعیت فعلی این مأموریت: <b>{{ submission.get_status_display }}</b></p></div>{% endif %}
</div></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/password_change.html": r'''{% extends "ashbah/base.html" %}
{% block title %}تغییر رمز عبور | اشباح{% endblock %}
{% block content %}
<section class="form-page reveal"><div class="form-card"><div class="form-card-heading"><span class="form-emoji">🔐</span><div><span class="section-kicker">ACCOUNT SECURITY</span><h1>رمز شخصی خودت رو بساز</h1><p>برای امنیت حساب، رمز اولیه رو به رمز دلخواه خودت تغییر بده.</p></div></div><form method="post" class="form-stack">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% for error in field.errors %}<small class="field-error">{{ error }}</small>{% endfor %}</label>{% endfor %}<button class="btn btn-primary btn-full" type="submit">ذخیره رمز جدید <span>🔒</span></button></form></div></section>
{% endblock %}
''',
    "ashbah/static/ashbah/js/ashbah.js": r'''(function () {
    "use strict";

    var root = document.documentElement;
    var toggle = document.getElementById("theme-toggle");
    var themeMeta = document.querySelector('meta[name="theme-color"]');

    function setTheme(theme) {
        root.dataset.theme = theme;
        try { localStorage.setItem("ashbah-theme", theme); } catch (error) { /* storage can be disabled */ }
        if (toggle) {
            toggle.setAttribute("aria-pressed", theme === "light" ? "true" : "false");
            toggle.setAttribute("aria-label", theme === "light" ? "فعال‌کردن تم تاریک" : "فعال‌کردن تم روشن");
            var label = toggle.querySelector(".theme-label");
            if (label) label.textContent = theme === "light" ? "تم تاریک" : "تم روشن";
        }
        if (themeMeta) themeMeta.setAttribute("content", theme === "light" ? "#f6f4fb" : "#10101b");
    }

    setTheme(root.dataset.theme || "dark");
    if (toggle) {
        toggle.addEventListener("click", function () {
            var next = root.dataset.theme === "light" ? "dark" : "light";
            setTheme(next);
            toggle.classList.remove("theme-pop");
            void toggle.offsetWidth;
            toggle.classList.add("theme-pop");
        });
    }

    root.classList.add("js-ready");
    var revealItems = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08, rootMargin: "0px 0px -24px 0px" });
        revealItems.forEach(function (item) { observer.observe(item); });
    } else {
        revealItems.forEach(function (item) { item.classList.add("is-visible"); });
    }

    var checklistForm = document.querySelector("[data-checklist-form]");
    if (checklistForm) {
        var boxes = Array.prototype.slice.call(checklistForm.querySelectorAll('input[type="checkbox"]'));
        var progressLabel = checklistForm.querySelector("[data-progress-label]");
        var progressBar = checklistForm.querySelector("[data-progress-bar]");
        var cheer = checklistForm.querySelector("[data-checklist-cheer]");
        var submitButton = checklistForm.querySelector("button[type='submit']");
        var total = boxes.length;
        var digits = "۰۱۲۳۴۵۶۷۸۹";
        function persianNumber(value) { return String(value).replace(/[0-9]/g, function (d) { return digits[Number(d)]; }); }
        function updateProgress() {
            var done = boxes.filter(function (box) { return box.checked; }).length;
            var percent = total ? (done / total) * 100 : 0;
            if (progressLabel) progressLabel.textContent = persianNumber(done) + " از " + persianNumber(total);
            if (progressBar) progressBar.style.width = percent + "%";
            boxes.forEach(function (box) {
                var row = box.closest(".check-row");
                if (row) row.classList.toggle("is-checked", box.checked);
            });
            if (cheer) {
                if (total && done === total) {
                    cheer.textContent = "🎉 همه‌شون انجام شدن! روح کوچولو داره شادی می‌کنه؛ حالا بفرستش برای مربی!";
                    cheer.classList.add("cheer-ready");
                } else if (done > 0) {
                    cheer.textContent = "👻 آفرین! " + persianNumber(total - done) + " مورد دیگه مونده؛ ادامه بده!";
                    cheer.classList.remove("cheer-ready");
                } else {
                    cheer.textContent = "👻 روح کوچولوی اشباح منتظر اولین تیک توئه!";
                    cheer.classList.remove("cheer-ready");
                }
            }
        }
        boxes.forEach(function (box) { box.addEventListener("change", updateProgress); });
        checklistForm.addEventListener("submit", function () {
            if (submitButton) {
                submitButton.classList.add("is-sending");
                submitButton.querySelector("span") && (submitButton.querySelector("span").textContent = "✨");
            }
        });
        updateProgress();
    }

    var toastGhost = document.getElementById("toast-ghost");
    document.querySelectorAll(".btn, .theme-toggle, .check-row").forEach(function (element) {
        element.addEventListener("click", function (event) {
            if (event.target.closest("input, textarea, select")) return;
            element.classList.remove("tap-wiggle");
            void element.offsetWidth;
            element.classList.add("tap-wiggle");
        });
    });

    document.querySelectorAll(".feature-card").forEach(function (card) {
        card.addEventListener("pointermove", function (event) {
            if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
            var rect = card.getBoundingClientRect();
            var x = (event.clientX - rect.left) / rect.width - 0.5;
            var y = (event.clientY - rect.top) / rect.height - 0.5;
            card.style.setProperty("--tilt-x", (y * -3).toFixed(2) + "deg");
            card.style.setProperty("--tilt-y", (x * 3).toFixed(2) + "deg");
        });
        card.addEventListener("pointerleave", function () {
            card.style.setProperty("--tilt-x", "0deg");
            card.style.setProperty("--tilt-y", "0deg");
        });
    });
})();
''',
    "ashbah/static/ashbah/css/ashbah.css": r'''@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap');

:root{font-family:"Vazirmatn",Tahoma,sans-serif;color-scheme:dark;--bg:#10101b;--bg-soft:#151522;--surface:rgba(27,26,43,.88);--surface-solid:#1b1a2b;--surface-2:#222137;--text:#f7f4ff;--muted:#aaa5bd;--muted-2:#817b96;--line:rgba(255,255,255,.09);--line-strong:rgba(177,149,255,.24);--primary:#a78bfa;--primary-2:#8057e8;--primary-soft:rgba(167,139,250,.13);--pink:#fb86ad;--blue:#77b7ff;--green:#57d9a5;--orange:#ffbd71;--shadow:0 24px 70px rgba(0,0,0,.24);--shadow-soft:0 12px 35px rgba(0,0,0,.15);--input:#11111e;--hero-glow:rgba(146,102,255,.19);--radius-xl:28px;--radius-lg:21px;--radius-md:15px;scroll-behavior:smooth}
:root[data-theme="light"]{color-scheme:light;--bg:#f6f4fb;--bg-soft:#eeebf7;--surface:rgba(255,255,255,.91);--surface-solid:#fff;--surface-2:#f2effa;--text:#252137;--muted:#706b82;--muted-2:#918ba2;--line:rgba(58,43,91,.11);--line-strong:rgba(124,83,205,.24);--primary:#7951d2;--primary-2:#6236c2;--primary-soft:rgba(121,81,210,.10);--pink:#d95c89;--blue:#397bc2;--green:#16895f;--orange:#c67b28;--shadow:0 24px 70px rgba(62,43,105,.10);--shadow-soft:0 12px 35px rgba(62,43,105,.08);--input:#faf9fd;--hero-glow:rgba(160,126,236,.18)}
*{box-sizing:border-box}html{min-width:320px}body{margin:0;min-height:100vh;overflow-x:hidden;color:var(--text);background:radial-gradient(ellipse at 87% 2%,var(--hero-glow),transparent 34rem),radial-gradient(ellipse at 3% 55%,rgba(255,118,166,.055),transparent 28rem),var(--bg);font-family:"Vazirmatn",Tahoma,sans-serif;transition:background .35s,color .35s}a{color:inherit;text-decoration:none}button,input,textarea,select{font:inherit}button{color:inherit}.shell{position:relative;z-index:1;width:min(1240px,calc(100% - 54px));margin:auto}.ambient{position:fixed;z-index:0;pointer-events:none;border-radius:50%;filter:blur(75px);opacity:.2;animation:ambientDrift 18s ease-in-out infinite alternate}.ambient-one{width:230px;height:230px;top:24%;right:-150px;background:#a78bfa}.ambient-two{width:180px;height:180px;bottom:5%;left:-120px;background:#fb86ad;animation-delay:-8s}
.topbar{min-height:94px;display:flex;align-items:center;justify-content:space-between;gap:22px;border-bottom:1px solid var(--line);position:relative}.brand{display:flex;align-items:center;gap:13px;min-width:190px}.brand-mark{position:relative;display:grid;place-items:center;width:49px;height:49px;border-radius:17px;color:#fff;background:linear-gradient(145deg,#b99bff,#8057e8 65%,#54319c);box-shadow:0 10px 28px rgba(128,87,232,.28);font-size:27px;font-weight:900;transition:transform .35s}.brand-mark:hover{transform:rotate(-9deg) scale(1.08)}.brand-spark{position:absolute;top:-7px;right:-7px;color:var(--orange);font-size:15px;font-style:normal;animation:sparkTwinkle 2s ease-in-out infinite}.brand-copy b,.brand-copy small{display:block}.brand-copy b{font-size:19px;letter-spacing:-.4px}.brand-copy small{margin-top:2px;color:var(--muted);font-size:10px}.topbar-actions{display:flex;align-items:center;gap:18px}.main-nav{display:flex;align-items:center;gap:23px;color:var(--muted);font-size:12px}.main-nav a{transition:color .2s,transform .2s}.main-nav a:hover{color:var(--primary);transform:translateY(-2px)}.main-nav form{margin:0}.nav-logout{padding:7px 12px;border:1px solid var(--line);border-radius:11px;background:transparent;color:var(--pink);font-size:11px;cursor:pointer;transition:.2s}.nav-logout:hover{background:rgba(251,134,173,.1);transform:translateY(-2px)}.theme-toggle{display:inline-flex;align-items:center;gap:8px;padding:9px 13px;border:1px solid var(--line);border-radius:13px;background:var(--surface);color:var(--text);font-size:10px;cursor:pointer;box-shadow:var(--shadow-soft);transition:transform .25s,border-color .25s,background .3s}.theme-toggle:hover{transform:translateY(-3px) rotate(-2deg);border-color:var(--line-strong)}.theme-icon{font-size:16px;line-height:1}.theme-sun{display:none;color:#c67b28}.theme-moon{color:var(--primary)}:root[data-theme="light"] .theme-sun{display:inline}:root[data-theme="light"] .theme-moon{display:none}.theme-pop{animation:pop .4s ease}
#main-content{min-height:calc(100vh - 190px);padding:44px 0 78px}.footer{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:24px 0 30px;border-top:1px solid var(--line);color:var(--muted-2)}.footer-brand{display:flex;align-items:center;gap:10px}.footer-ghost{font-size:24px;display:inline-block;animation:ghostFloat 3s ease-in-out infinite}.footer-brand b,.footer-brand small{display:block}.footer-brand b{font-size:12px;color:var(--text)}.footer-brand small{font-size:9px}.footer-stamp{direction:ltr;letter-spacing:2px;font-size:9px}.footer-stamp i{color:var(--primary);font-style:normal;margin-left:7px}.messages{display:grid;gap:10px;margin-bottom:20px}.message{display:flex;align-items:center;gap:10px;padding:13px 17px;border:1px solid var(--line);border-radius:15px;background:var(--surface);box-shadow:var(--shadow-soft);font-size:12px}.message-dot{width:8px;height:8px;border-radius:50%;background:var(--primary);box-shadow:0 0 12px currentColor}.message.success{color:var(--green)}.message.error{color:var(--pink)}.message.warning{color:var(--orange)}.message.info{color:var(--blue)}.toast-ghost{position:fixed;z-index:8;right:22px;bottom:18px;font-size:23px;opacity:0;pointer-events:none}.tap-wiggle{animation:tinyWiggle .38s ease}
.eyebrow,.section-kicker{display:inline-flex;align-items:center;gap:8px;color:var(--primary);font-size:10px;font-weight:800;letter-spacing:1.55px}.eyebrow-fa{color:var(--muted-2);letter-spacing:0;font-weight:500}.live-dot{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 0 4px color-mix(in srgb,var(--green) 15%,transparent);animation:livePulse 1.8s infinite}.home-hero{position:relative;min-height:560px;display:grid;place-items:center;overflow:hidden;padding:40px 18px 56px;border:1px solid var(--line);border-radius:0 0 38px 38px;background:linear-gradient(140deg,color-mix(in srgb,var(--surface-solid) 72%,transparent),color-mix(in srgb,var(--surface-2) 32%,transparent));box-shadow:var(--shadow-soft)}.hero-copy-wrap{position:relative;z-index:2;max-width:760px;text-align:center}.hero-mascot{position:relative;display:grid;place-items:center;width:112px;height:105px;margin:26px auto 23px;border-radius:38px 38px 32px 32px;background:linear-gradient(150deg,#c7b1ff,#8963e9 74%);box-shadow:0 18px 55px rgba(137,99,233,.28);color:#fff;font-size:39px;animation:ghostFloat 3.2s ease-in-out infinite;transform-origin:50% 80%}.hero-mascot:before,.hero-mascot:after{content:"";position:absolute;bottom:-1px;width:28px;height:22px;background:inherit;border-radius:0 0 18px 18px}.hero-mascot:before{right:12px;transform:rotate(12deg)}.hero-mascot:after{left:12px;transform:rotate(-12deg)}.mascot-face{position:relative;z-index:1;margin-top:3px;font-size:30px;font-weight:900;letter-spacing:3px}.mascot-arm{position:absolute;right:-16px;top:40px;color:#a78bfa;font-size:31px;font-style:normal;transform-origin:left center;animation:armWave 2.2s ease-in-out infinite}.mascot-shadow{position:absolute;z-index:-1;bottom:-24px;width:76px;height:12px;border-radius:50%;background:rgba(64,41,108,.18);filter:blur(7px);animation:shadowPulse 3.2s ease-in-out infinite}.home-hero h1{margin:0;font-size:clamp(34px,5.5vw,62px);font-weight:900;line-height:1.55;letter-spacing:-1.6px}.home-hero h1 span,.dashboard-heading h1 span,.auth-story h1 span{color:var(--primary);text-shadow:0 8px 32px color-mix(in srgb,var(--primary) 25%,transparent)}.hero-lead{max-width:650px;margin:15px auto 25px;color:var(--muted);font-size:14px;line-height:2.25}.hero-actions{display:flex;justify-content:center;flex-wrap:wrap;gap:13px}.btn{position:relative;display:inline-flex;align-items:center;justify-content:center;gap:12px;min-height:46px;padding:12px 19px;border:1px solid transparent;border-radius:14px;font-size:12px;font-weight:800;cursor:pointer;overflow:hidden;isolation:isolate;transition:transform .22s,box-shadow .22s,background .25s,border-color .25s}.btn:before{content:"";position:absolute;z-index:-1;inset:0;transform:translateX(-120%);background:linear-gradient(105deg,transparent,rgba(255,255,255,.22),transparent);transition:transform .55s}.btn:hover:before{transform:translateX(120%)}.btn:hover{transform:translateY(-4px) scale(1.015)}.btn:active{transform:translateY(0) scale(.98)}.btn-primary{background:linear-gradient(115deg,#9b75f1,#7650d7);color:#fff;box-shadow:0 11px 26px rgba(118,80,215,.24)}.btn-primary:hover{box-shadow:0 16px 34px rgba(118,80,215,.32)}.btn-soft{background:var(--surface);border-color:var(--line);color:var(--text)}.btn-danger{background:rgba(251,95,137,.12);border-color:rgba(251,95,137,.24);color:var(--pink)}.btn-large{min-height:54px;padding:14px 23px;border-radius:16px;font-size:13px}.btn-full{width:100%}.btn-small{min-height:39px;padding:9px 14px;font-size:10px}.btn-spark{color:var(--orange)}.hero-footnote{display:flex;justify-content:center;align-items:center;gap:7px;margin-top:24px;color:var(--muted-2);font-size:10px}.hero-side-note{position:absolute;z-index:1;padding:11px 15px;border:1px solid var(--line);border-radius:15px;background:var(--surface);box-shadow:var(--shadow-soft);font-size:10px;color:var(--muted);animation:floatNote 4s ease-in-out infinite}.hero-side-note b{margin-right:5px;color:var(--primary)}.note-left{left:7%;top:26%;transform:rotate(-7deg)}.note-right{right:6%;bottom:22%;transform:rotate(5deg);animation-delay:-1.7s}.hero-orbit{position:absolute;width:330px;height:330px;border:1px dashed var(--line-strong);border-radius:50%;pointer-events:none;animation:orbitSpin 32s linear infinite}.orbit-a{left:-160px;top:-185px}.orbit-b{right:-190px;bottom:-220px;width:420px;height:420px;animation-direction:reverse}.intro-strip{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:22px 0 55px}.intro-strip>div{display:flex;align-items:center;gap:13px;padding:17px 19px;border:1px solid var(--line);border-radius:17px;background:var(--surface);box-shadow:var(--shadow-soft);transition:transform .25s}.intro-strip>div:hover{transform:translateY(-5px)}.strip-icon{display:grid;place-items:center;width:42px;height:42px;flex:0 0 42px;border-radius:14px;background:var(--primary-soft);font-size:19px}.intro-strip b,.intro-strip small{display:block}.intro-strip b{font-size:11px}.intro-strip small{margin-top:3px;color:var(--muted);font-size:9px}.section-heading{display:flex;align-items:end;justify-content:space-between;gap:15px;margin-bottom:19px}.section-heading h2{margin:5px 0 0;font-size:25px}.section-heading>p{margin:0;color:var(--muted);font-size:11px}.feature-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:17px}.feature-card{--tilt-x:0deg;--tilt-y:0deg;position:relative;min-height:240px;padding:24px;border:1px solid var(--line);border-radius:22px;background:var(--surface);box-shadow:var(--shadow-soft);overflow:hidden;transform:perspective(900px) rotateX(var(--tilt-x)) rotateY(var(--tilt-y));transition:transform .18s,border-color .25s,background .3s}.feature-card:after{content:"";position:absolute;width:150px;height:150px;left:-65px;bottom:-85px;border-radius:50%;background:var(--primary-soft)}.feature-card:hover{border-color:var(--line-strong)}.feature-number{position:absolute;top:19px;left:22px;color:var(--muted-2);font-size:11px;letter-spacing:1.5px}.feature-emoji{display:grid;place-items:center;width:52px;height:52px;border-radius:17px;background:var(--primary-soft);font-size:24px;transition:transform .4s}.feature-card:hover .feature-emoji{transform:rotate(-12deg) scale(1.13)}.feature-card h3{margin:20px 0 8px;font-size:17px}.feature-card p{max-width:290px;margin:0;color:var(--muted);font-size:11px;line-height:2.1}.feature-bottom{position:absolute;right:24px;bottom:20px;color:var(--primary);font-size:10px}.feature-bottom b{margin-right:5px}.bottom-callout{display:flex;align-items:center;gap:15px;margin-top:20px;padding:17px 22px;border:1px solid var(--line-strong);border-radius:18px;background:linear-gradient(100deg,var(--primary-soft),var(--surface));}.callout-ghost{font-size:34px;animation:ghostFloat 3.8s ease-in-out infinite}.bottom-callout b,.bottom-callout small{display:block}.bottom-callout b{font-size:12px}.bottom-callout small{margin-top:3px;color:var(--muted);font-size:10px}.callout-stars{margin-right:auto;color:var(--orange);letter-spacing:4px;animation:sparkTwinkle 2.3s infinite}
.auth-layout{display:grid;grid-template-columns:1fr minmax(350px,470px);align-items:center;gap:clamp(36px,7vw,100px);max-width:1060px;min-height:570px;margin:auto}.auth-story{position:relative;padding:28px 0}.auth-story h1{margin:14px 0 10px;font-size:clamp(36px,5vw,54px);line-height:1.5}.auth-story p{max-width:420px;color:var(--muted);font-size:13px;line-height:2.2}.auth-mascot{display:grid;place-items:center;width:90px;height:90px;margin:25px 0 14px;border:1px solid var(--line-strong);border-radius:28px;background:var(--surface);font-size:41px;box-shadow:var(--shadow-soft);animation:ghostFloat 3.5s ease-in-out infinite}.manager-mascot{animation:detectiveBob 3.8s ease-in-out infinite}.story-chip{display:inline-flex;margin-top:15px;padding:10px 14px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--muted);font-size:10px}.auth-card,.form-card{padding:clamp(25px,4vw,38px);border:1px solid var(--line);border-radius:26px;background:var(--surface);box-shadow:var(--shadow)}.auth-card{position:relative;overflow:hidden}.auth-card:after{content:"";position:absolute;width:180px;height:180px;top:-115px;left:-100px;border-radius:50%;background:var(--primary-soft)}.auth-card-top{display:flex;align-items:center;gap:12px}.auth-icon{display:grid;place-items:center;width:45px;height:45px;border-radius:15px;background:var(--primary-soft);font-size:21px}.auth-card h2{margin:22px 0 3px;font-size:25px}.muted{color:var(--muted);font-size:11px;line-height:2}.form-stack{display:grid;gap:17px;margin-top:24px}.form-stack label{display:grid;gap:8px;color:var(--text);font-size:11px;font-weight:700}.form-stack input,.form-stack textarea,.form-stack select{width:100%;min-height:48px;padding:12px 14px;border:1px solid var(--line);border-radius:13px;outline:none;background:var(--input);color:var(--text);font-size:12px;transition:border-color .2s,box-shadow .2s,background .3s}.form-stack input:focus,.form-stack textarea:focus,.form-stack select:focus{border-color:var(--primary);box-shadow:0 0 0 4px var(--primary-soft)}.form-stack textarea{min-height:130px;resize:vertical;line-height:2}.form-stack input[type="date"]{color-scheme:dark}:root[data-theme="light"] .form-stack input[type="date"]{color-scheme:light}.form-stack input[type="checkbox"]{width:18px;min-height:18px;accent-color:var(--primary)}.back-link{display:inline-flex;margin-top:19px;color:var(--muted);font-size:10px;transition:color .2s}.back-link:hover{color:var(--primary)}.card-wink{margin-top:20px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted-2);font-size:9px}.field-help{color:var(--muted-2);font-size:9px;font-weight:400}.field-error{color:var(--pink);font-size:10px}.form-page{max-width:850px;margin:auto}.form-card-heading{display:flex;align-items:center;gap:17px;margin-bottom:23px}.form-card-heading h1{margin:5px 0 2px;font-size:24px}.form-card-heading p{margin:0;color:var(--muted);font-size:10px;line-height:2}.form-emoji{display:grid;place-items:center;width:64px;height:64px;flex:0 0 64px;border-radius:21px;background:var(--primary-soft);font-size:30px;animation:softBob 4s ease-in-out infinite}.notice-box{display:flex;align-items:flex-start;gap:11px;padding:14px 16px;border:1px solid var(--line-strong);border-radius:15px;background:var(--primary-soft);color:var(--muted);font-size:10px;line-height:2}.notice-box>span{font-size:18px}.notice-box p{margin:0}.notice-box b{color:var(--text)}.success-box{border-color:color-mix(in srgb,var(--green) 25%,transparent);background:color-mix(in srgb,var(--green) 9%,transparent)}
.dashboard-heading{display:flex;align-items:center;justify-content:space-between;gap:22px;margin:0 0 25px}.dashboard-heading h1{margin:8px 0 3px;font-size:clamp(25px,4vw,36px)}.dashboard-heading p{margin:0;color:var(--muted);font-size:11px}.wave{display:inline-block;transform-origin:70% 70%;animation:waveHello 2.5s ease-in-out infinite}.username-chip{padding:10px 14px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--primary);direction:ltr;font-size:10px}.stats-grid{display:grid;gap:14px;margin-bottom:19px}.stats-four{grid-template-columns:repeat(4,1fr)}.stats-three{grid-template-columns:repeat(3,1fr)}.stat-card{position:relative;min-height:151px;padding:19px 20px;border:1px solid var(--line);border-radius:19px;background:var(--surface);box-shadow:var(--shadow-soft);overflow:hidden;transition:transform .25s,border-color .25s}.stat-card:hover{transform:translateY(-5px);border-color:var(--line-strong)}.stat-card:after{content:"";position:absolute;width:90px;height:90px;left:-40px;bottom:-55px;border-radius:50%;background:var(--primary-soft)}.stat-icon{display:grid;place-items:center;width:37px;height:37px;margin-bottom:10px;border-radius:12px;font-size:17px}.stat-violet{background:rgba(167,139,250,.14)}.stat-green{background:rgba(87,217,165,.13)}.stat-blue{background:rgba(119,183,255,.14)}.stat-orange{background:rgba(255,189,113,.16)}.stat-card small,.stat-card strong,.stat-card em{display:block}.stat-card small{color:var(--muted);font-size:10px}.stat-card strong{margin:3px 0;font-size:30px;font-weight:900;line-height:1.45}.stat-card em{color:var(--muted-2);font-size:9px;font-style:normal}.stat-highlight{border-color:var(--line-strong)}.content-card{margin-top:17px;padding:24px 26px;border:1px solid var(--line);border-radius:22px;background:var(--surface);box-shadow:var(--shadow-soft)}.content-card-head{display:flex;align-items:center;justify-content:space-between;gap:13px;margin-bottom:16px}.content-card-head h2{margin:5px 0 0;font-size:19px}.heading-count{display:inline-grid;place-items:center;min-width:25px;height:25px;margin-right:5px;padding:0 6px;border-radius:9px;background:var(--primary-soft);color:var(--primary);font-size:10px}.heading-hint{color:var(--muted-2);font-size:10px}.text-link{color:var(--primary);font-size:10px;transition:transform .2s}.text-link:hover{transform:translateX(-3px)}.member-list,.task-list{display:grid}.member-row,.task-row{display:flex;align-items:center;gap:13px;min-height:68px;padding:12px 5px;border-top:1px solid var(--line);transition:background .2s,transform .2s}.member-row:hover,.task-row:hover{background:color-mix(in srgb,var(--primary-soft) 48%,transparent)}.member-avatar{display:grid;place-items:center;width:42px;height:42px;flex:0 0 42px;border-radius:15px;background:linear-gradient(140deg,var(--primary-soft),rgba(251,134,173,.12));color:var(--primary);font-size:16px;font-weight:900}.member-main,.task-main{display:grid;gap:4px;flex:1;min-width:0}.member-main b,.task-main b{font-size:11px}.member-main small,.task-main small{color:var(--muted);font-size:9px}.member-main i,.task-main i{color:var(--primary);font-style:normal;margin:0 3px}.status-pill{display:inline-flex;align-items:center;gap:5px;padding:6px 10px;border:1px solid var(--line);border-radius:30px;background:var(--surface-2);color:var(--muted);white-space:nowrap;font-size:9px}.status-active{border-color:rgba(87,217,165,.2);background:rgba(87,217,165,.09);color:var(--green)}.status-inactive{color:var(--muted-2)}.text-action{border:0;background:transparent;color:var(--primary);font-size:9px;cursor:pointer}.text-action:hover{color:var(--pink)}.task-type-icon{display:grid;place-items:center;width:42px;height:42px;flex:0 0 42px;border-radius:14px;background:var(--primary-soft);font-size:18px}.task-status{margin-right:auto}.row-arrow{color:var(--primary);transition:transform .2s}.task-row:hover .row-arrow{transform:translateX(-5px)}.empty-state,.empty-inline{text-align:center;padding:35px 15px;color:var(--muted)}.empty-emoji{display:block;margin-bottom:10px;font-size:35px;animation:ghostFloat 3.5s ease-in-out infinite}.empty-state h3{margin:5px 0;color:var(--text);font-size:15px}.empty-state p,.empty-inline{font-size:10px;line-height:2}.empty-state .btn{margin-top:10px}
.task-page{max-width:850px}.task-card{padding:clamp(22px,4vw,38px)}.task-hero-line{display:flex;align-items:center;gap:16px}.task-hero-icon{display:grid;place-items:center;width:62px;height:62px;flex:0 0 62px;border-radius:20px;background:var(--primary-soft);font-size:29px;animation:softBob 4s ease-in-out infinite}.task-hero-line h1{margin:5px 0 0;font-size:clamp(21px,3vw,29px)}.task-hero-line .muted{margin:4px 0 0}.task-description{margin:20px 0;color:var(--muted);font-size:12px;line-height:2.2}.task-meta{display:flex;align-items:center;gap:13px;flex-wrap:wrap;margin:17px 0 22px;color:var(--muted);font-size:10px}.checklist-form{margin-top:25px}.checklist-top{display:flex;align-items:center;justify-content:space-between;gap:15px}.checklist-top b,.checklist-top small{display:block}.checklist-top b{font-size:13px}.checklist-top small{margin-top:3px;color:var(--muted);font-size:9px}.check-progress-label{padding:7px 11px;border-radius:10px;background:var(--primary-soft);color:var(--primary);font-size:10px;font-weight:800}.progress-track{height:9px;margin:12px 0 17px;overflow:hidden;border-radius:20px;background:var(--surface-2)}.progress-track span{display:block;width:0;height:100%;border-radius:inherit;background:linear-gradient(90deg,var(--primary),var(--pink));box-shadow:0 0 13px var(--primary);transition:width .35s cubic-bezier(.2,.8,.2,1)}.checks-list{display:grid;gap:10px}.check-row{display:flex;align-items:center;gap:12px;min-height:57px;padding:12px 15px;border:1px solid var(--line);border-radius:15px;background:var(--surface);cursor:pointer;transition:transform .2s,border-color .2s,background .25s}.check-row:hover{transform:translateX(-3px);border-color:var(--line-strong)}.check-row input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}.fake-check{display:grid;place-items:center;width:23px;height:23px;flex:0 0 23px;border:1.5px solid var(--muted-2);border-radius:8px;color:transparent;transition:transform .25s,background .25s,border-color .25s}.fake-check b{font-size:14px}.check-copy{flex:1;font-size:11px}.check-done{color:var(--green);font-size:9px;opacity:0;transform:translateX(5px);transition:.2s}.check-row.is-checked{border-color:color-mix(in srgb,var(--green) 40%,var(--line));background:color-mix(in srgb,var(--green) 7%,var(--surface))}.check-row.is-checked .fake-check,.review-check-row.is-done .fake-check{border-color:var(--green);background:var(--green);color:#fff;transform:scale(1.06)}.check-row.is-checked .check-copy{color:var(--green)}.check-row.is-checked .check-done{opacity:1;transform:translateX(0)}.check-row input:focus-visible+.fake-check{outline:3px solid var(--primary-soft);outline-offset:3px}.check-row input:disabled{cursor:not-allowed}.checklist-cheer{padding:12px 14px;border:1px dashed var(--line-strong);border-radius:13px;background:var(--primary-soft);color:var(--muted);font-size:10px;line-height:1.9;transition:background .25s}.checklist-cheer.cheer-ready{border-color:rgba(87,217,165,.36);background:rgba(87,217,165,.1);color:var(--green);animation:cheerPop .5s ease}.submit-mission{min-height:54px;font-size:13px}.submit-mission span{font-size:16px;transition:transform .3s}.submit-mission:hover span{transform:translate(4px,-3px) rotate(12deg)}.submit-mission.is-sending{filter:saturate(1.2)}.answer-label textarea{min-height:190px}.review-checks{display:grid;gap:9px;margin-top:22px}.review-check-row{display:flex;align-items:center;gap:12px;padding:12px 14px;border:1px solid var(--line);border-radius:13px;background:var(--surface)}.review-check-row .fake-check{width:21px;height:21px;flex-basis:21px}.review-check-row small{margin-right:auto;color:var(--muted);font-size:9px}.review-check-row.is-done{border-color:rgba(87,217,165,.24)}.review-check-row.is-done small{color:var(--green)}.answer-review{margin:22px 0;padding:17px;border:1px solid var(--line);border-radius:15px;background:var(--surface-2)}.answer-review>div{margin-top:12px;color:var(--text);font-size:12px;line-height:2.2}.review-form{margin-top:24px}.review-actions{display:flex;gap:11px;flex-wrap:wrap}
.reveal{opacity:1;transform:none}.js-ready .reveal{opacity:0;transform:translateY(18px);transition:opacity .65s ease,transform .65s cubic-bezier(.2,.7,.2,1)}.js-ready .reveal.is-visible{opacity:1;transform:translateY(0)}.feature-card.reveal:nth-child(2){transition-delay:.08s}.feature-card.reveal:nth-child(3){transition-delay:.16s}.stat-card.reveal:nth-child(2){transition-delay:.06s}.stat-card.reveal:nth-child(3){transition-delay:.12s}.stat-card.reveal:nth-child(4){transition-delay:.18s}
@keyframes ghostFloat{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-12px) rotate(3deg)}}@keyframes armWave{0%,100%{transform:rotate(-15deg)}50%{transform:rotate(28deg)}}@keyframes shadowPulse{0%,100%{transform:scaleX(1);opacity:.65}50%{transform:scaleX(.72);opacity:.3}}@keyframes floatNote{0%,100%{translate:0 0}50%{translate:0 -10px}}@keyframes orbitSpin{to{transform:rotate(360deg)}}@keyframes ambientDrift{from{transform:translate3d(0,0,0)}to{transform:translate3d(35px,-25px,0)}}@keyframes sparkTwinkle{0%,100%{opacity:.5;transform:scale(.8) rotate(0)}50%{opacity:1;transform:scale(1.2) rotate(35deg)}}@keyframes livePulse{0%,100%{box-shadow:0 0 0 3px color-mix(in srgb,var(--green) 12%,transparent)}50%{box-shadow:0 0 0 7px color-mix(in srgb,var(--green) 0%,transparent)}}@keyframes pop{0%{transform:scale(.85)}65%{transform:scale(1.08)}100%{transform:scale(1)}}@keyframes tinyWiggle{0%,100%{rotate:0deg}25%{rotate:-2deg}75%{rotate:2deg}}@keyframes softBob{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-5px) rotate(2deg)}}@keyframes detectiveBob{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-8px) rotate(3deg)}}@keyframes waveHello{0%,55%,100%{transform:rotate(0)}62%{transform:rotate(18deg)}69%{transform:rotate(-8deg)}76%{transform:rotate(18deg)}83%{transform:rotate(0)}}@keyframes cheerPop{0%{transform:scale(.97)}60%{transform:scale(1.015)}100%{transform:scale(1)}}
@media(max-width:900px){.shell{width:min(100% - 36px,1240px)}.topbar{min-height:82px}.main-nav{gap:14px}.topbar-actions{gap:12px}.auth-layout{gap:35px;grid-template-columns:1fr minmax(320px,420px)}.stats-four{grid-template-columns:repeat(2,1fr)}.home-hero{min-height:520px}.note-left{left:3%}.note-right{right:3%}}
@media(max-width:680px){.shell{width:calc(100% - 26px)}.topbar{align-items:flex-start;padding:15px 0;min-height:auto;flex-wrap:wrap}.topbar-actions{width:100%;justify-content:space-between}.main-nav{gap:15px;flex-wrap:wrap}.theme-toggle{padding:8px 10px}.theme-label{font-size:9px}#main-content{padding:25px 0 52px}.home-hero{min-height:0;padding:42px 15px 35px;border-radius:0 0 25px 25px}.hero-mascot{width:90px;height:86px;margin:23px auto 19px;border-radius:30px;font-size:31px}.mascot-face{font-size:25px}.home-hero h1{font-size:36px}.hero-lead{font-size:12px}.hero-side-note{display:none}.intro-strip{grid-template-columns:1fr;margin:15px 0 38px}.intro-strip>div{padding:13px 15px}.section-heading{align-items:flex-start;flex-direction:column}.section-heading h2{font-size:22px}.section-heading>p{font-size:10px}.feature-grid{grid-template-columns:1fr}.feature-card{min-height:210px}.bottom-callout{padding:14px}.callout-stars{display:none}.auth-layout{grid-template-columns:1fr;gap:13px;min-height:0}.auth-story{padding:10px 0}.auth-mascot{width:67px;height:67px;margin:14px 0 8px;border-radius:21px;font-size:31px}.auth-story h1{font-size:34px;margin:8px 0}.auth-story p{font-size:11px}.story-chip{margin-top:3px}.auth-card{padding:24px}.dashboard-heading{align-items:flex-start;flex-direction:column}.dashboard-heading h1{font-size:27px}.stats-three{grid-template-columns:repeat(3,1fr);gap:8px}.stat-card{min-height:130px;padding:13px}.stat-card strong{font-size:25px}.stat-card em{font-size:8px}.stat-icon{width:32px;height:32px}.content-card{padding:17px 15px}.content-card-head h2{font-size:16px}.member-row,.task-row{gap:8px;min-height:62px}.member-avatar,.task-type-icon{width:36px;height:36px;flex-basis:36px}.member-main b,.task-main b{font-size:10px}.member-main small,.task-main small{font-size:8px}.text-action{max-width:65px;font-size:8px}.status-pill{padding:5px 7px;font-size:8px}.form-card{padding:23px 18px}.form-card-heading{align-items:flex-start}.form-card-heading h1{font-size:20px}.form-emoji{width:52px;height:52px;flex-basis:52px;font-size:24px}.task-hero-icon{width:51px;height:51px;flex-basis:51px;border-radius:16px;font-size:24px}.task-hero-line h1{font-size:21px}.review-actions .btn{flex:1}.footer-stamp{font-size:7px;letter-spacing:1px}}
@media(max-width:390px){.brand{min-width:0}.brand-copy b{font-size:16px}.main-nav{font-size:10px;gap:10px}.stats-three{grid-template-columns:1fr}.stat-card{min-height:0}.stat-card strong{font-size:24px}.task-status{display:none}.member-row .status-pill{display:none}.home-hero h1{font-size:31px}.hero-actions{flex-direction:column}.hero-actions .btn{width:100%}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}.js-ready .reveal{opacity:1;transform:none}.feature-card{transform:none!important}}
''',
}

for relative_path, content in FILES.items():
    destination = ROOT / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content.lstrip("\n"), encoding="utf-8")
    print(f"Updated: {relative_path}")

print("\nقالب‌ها و پوسته جدید اشباح با موفقیت نصب شدند.")
print("مرحله بعد: python manage.py check")
