"""Idempotent, verified baseline data seeder for JanAdhikar."""

from datetime import datetime, timedelta, timezone
import os
from sqlalchemy.orm import Session

from app.ai.providers import get_embedding_provider
from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.seed_states import STATES_AND_UTS
from app.models.models import (
    AuditLog,
    Category,
    DiagnosticRule,
    District,
    EligibilityRule,
    KnowledgeArticle,
    KnowledgeChunk,
    OfficialSource,
    ProblemType,
    RequiredDocument,
    Scheme,
    SchemeScope,
    SchemeVersion,
    State,
    Template,
    TemplateVersion,
    User,
    UserPreference,
    UserSession,
    VerificationRecord,
)


def harden_legacy_demo_accounts(db: Session) -> dict[str, int]:
    """In production, disable any legacy seeded demo accounts still carrying the public seed password,
    and optionally promote an explicitly configured verified operator via BOOTSTRAP_SUPERADMIN_EMAIL.
    """
    if get_settings().environment.lower() != "production":
        return {"disabled_demo_accounts": 0, "promoted_superadmins": 0}

    now = datetime.now(timezone.utc)
    demo_emails = {
        "superadmin@janadhikar.org",
        "editor@janadhikar.org",
        "reviewer@janadhikar.org",
        "approver@janadhikar.org",
        "citizen@janadhikar.org",
    }
    disabled_count = 0
    for u in db.query(User).filter(User.email.in_(demo_emails)).all():
        if u.password_hash and verify_password("JanAdhikar@2026!", u.password_hash):
            u.password_hash = None
            u.account_status = "system_disabled"
            u.is_active = False
            u.session_version += 1
            for sess in db.query(UserSession).filter(UserSession.user_id == u.id, UserSession.revoked_at.is_(None)).all():
                sess.revoked_at = now
            db.add(
                AuditLog(
                    actor_id=None,
                    action="legacy_demo_seed_disabled",
                    resource_type="user",
                    resource_id=str(u.id),
                    details_json={"email": u.email},
                    ip_hash="system-startup",
                )
            )
            disabled_count += 1

    promoted_count = 0
    op_email = os.getenv("BOOTSTRAP_SUPERADMIN_EMAIL", "").strip().lower()
    if op_email and op_email not in demo_emails:
        op_user = (
            db.query(User)
            .filter(
                User.email == op_email,
                User.email_verified == True,  # noqa: E712
                User.is_active == True,  # noqa: E712
                User.account_status == "active",
            )
            .first()
        )
        if op_user and op_user.role != "super_admin":
            op_user.role = "super_admin"
            op_user.session_version += 1
            db.add(
                AuditLog(
                    actor_id=None,
                    action="bootstrap_superadmin_promoted",
                    resource_type="user",
                    resource_id=str(op_user.id),
                    details_json={"role": "super_admin"},
                    ip_hash="system-startup",
                )
            )
            promoted_count += 1

    if disabled_count or promoted_count:
        db.commit()
    return {"disabled_demo_accounts": disabled_count, "promoted_superadmins": promoted_count}


def _utc_verified() -> datetime:
    return datetime(2026, 11, 28, 0, 0, 0, tzinfo=timezone.utc)


def _sync_verified_state_portal_urls(db: Session) -> None:
    """Repair retired .gov.in/.nic.in URLs on existing databases without overwriting custom edits."""
    replacements = {
        "AP": ("grievance_portal_url", "https://spandana.ap.gov.in", "https://meekosam.ap.gov.in"),
        "AN": ("official_portal_url", "https://www.andaman.gov.in", "https://andamannicobar.gov.in"),
        "JK": ("grievance_portal_url", "https://jkigms.jk.gov.in", "https://samadhan.jk.gov.in"),
    }
    changed = False
    for code, (field, old_url, new_url) in replacements.items():
        st = db.query(State).filter(State.code == code).first()
        if st and getattr(st, field) == old_url:
            setattr(st, field, new_url)
            changed = True
    if changed:
        db.commit()


def seed_all(db: Session) -> None:
    if db.query(State).count() > 0:
        _sync_verified_state_portal_urls(db)
        return

    now = _utc_verified()
    embedder = get_embedding_provider()

    # 1. States & Union Territories (28 + 8 = 36)
    state_map: dict[str, State] = {}
    for code, name_en, name_hi, rtype, capital, portal_url, grievance_url, vstatus, districts in STATES_AND_UTS:
        st = State(
            code=code,
            name_en=name_en,
            name_hi=name_hi,
            region_type=rtype,
            capital=capital,
            official_portal_url=portal_url,
            grievance_portal_url=grievance_url,
            verification_status=vstatus,
            coverage_notes=(
                "Central government schemes verified nationwide. State portal & grievance directory linked."
                if vstatus != "national_baseline_verified"
                else "Central government schemes verified nationwide. State-specific deep scheme rules pending local verification."
            ),
            last_verified_at=now,
        )
        db.add(st)
        db.flush()
        state_map[code] = st
        for d_name in districts:
            db.add(
                District(
                    state_id=st.id,
                    name_en=d_name,
                    name_hi=d_name,
                    helpline_info=f"District Collectorate / e-District Facilitation Desk, {d_name}",
                )
            )

    # 2. Seed RBAC Users (separated roles so author != approver can be verified)
    # Security invariant: NEVER seed hardcoded active credentials in production!
    is_prod = get_settings().environment.lower() == "production"
    bootstrap_admin_pw = os.getenv("BOOTSTRAP_SUPERADMIN_PASSWORD", "").strip()
    bootstrap_admin_email = os.getenv("BOOTSTRAP_SUPERADMIN_EMAIL", "superadmin@janadhikar.org").strip().lower()

    seed_users = [
        ("superadmin@janadhikar.org", "Aarav Sharma (Super Admin)", "super_admin", None, "+919000000001"),
        ("editor@janadhikar.org", "Priya Nair (Content Editor)", "content_editor", None, "+919000000002"),
        ("reviewer@janadhikar.org", "Rajesh Verma (Reviewer)", "reviewer", None, "+919000000003"),
        ("approver@janadhikar.org", "Meera Iyer (Approver)", "approver", None, "+919000000004"),
    ]
    if not is_prod:
        seed_users.append(("citizen@janadhikar.org", "Ramesh Kumar (Citizen Demo)", "citizen", "UP", "+919000000005"))

    user_map: dict[str, User] = {}
    for email, name, role, st_code, phone in seed_users:
        if is_prod:
            if role == "super_admin" and len(bootstrap_admin_pw) >= 12:
                email_val = bootstrap_admin_email
                pw_hash = hash_password(bootstrap_admin_pw)
                acct_status = "active"
                active_flag = True
                verified_flag = True
            else:
                email_val = email
                pw_hash = None
                acct_status = "system_disabled"
                active_flag = False
                verified_flag = False
        else:
            email_val = email
            pw_hash = hash_password("JanAdhikar@2026!")
            acct_status = "active"
            active_flag = True
            verified_flag = True

        u = User(
            email=email_val,
            email_verified=verified_flag,
            phone_number=phone if verified_flag else None,
            phone_verified=verified_flag,
            full_name=name,
            password_hash=pw_hash,
            authentication_provider="password" if pw_hash else "disabled",
            account_status=acct_status,
            role=role,
            assigned_state_code=st_code,
            is_active=active_flag,
            password_changed_at=now if pw_hash else None,
        )
        db.add(u)
        db.flush()
        user_map[role] = u
        db.add(
            UserPreference(
                user_id=u.id,
                preferred_language="en",
                state_id=state_map[st_code].id if st_code and st_code in state_map else None,
            )
        )

    # 3. Service Categories
    categories_data = [
        ("pensions", "Social Security & Pensions", "सामाजिक सुरक्षा एवं पेंशन", "Old-age, widow, disability pensions and NSAP/state benefits.", "वृद्धावस्था, विधवा, दिव्यांग पेंशन और सामाजिक सुरक्षा लाभ।", "ShieldCheck", 1),
        ("agriculture", "Farmer & Agriculture", "किसान एवं कृषि सहायता", "PM-KISAN, crop insurance, soil health, and agricultural support.", "पीएम-किसान, फसल बीमा और कृषि सहायता योजनाएं।", "Sprout", 2),
        ("education", "Education & Scholarships", "शिक्षा एवं छात्रवृत्ति", "Central and state scholarships, NSP portals, and student aid.", "केंद्रीय व राज्य छात्रवृत्ति, NSP पोर्टल और शिक्षा सहायता।", "GraduationCap", 3),
        ("healthcare", "Healthcare & Insurance", "स्वास्थ्य एवं चिकित्सा सहायता", "Ayushman Bharat PM-JAY, maternal benefits, and hospital navigation.", "आयुष्मान भारत PM-JAY, मातृत्व लाभ और स्वास्थ्य सेवाएं।", "HeartPulse", 4),
        ("employment", "Employment & Skills", "रोजगार एवं कौशल विकास", "MGNREGA, e-Shram, PM Vishwakarma, and worker welfare.", "मनरेगा, ई-श्रम, पीएम विश्वकर्मा और श्रमिक कल्याण।", "Briefcase", 5),
        ("food-ration", "Ration & Food Security", "राशन एवं खाद्य सुरक्षा", "NFSA, One Nation One Ration Card (ONORC), and PDS e-KYC.", "NFSA, वन नेशन वन राशन कार्ड और PDS सहायता।", "Wheat", 6),
        ("civic-grievance", "Civic & Public Grievances", "नागरिक शिकायत एवं जनसुनवाई", "CPGRAMS, municipal services, water, roads, and delay redressal.", "CPGRAMS, नगर निगम सेवाएं, जल, सड़क और शिकायत निवारण।", "Building2", 7),
        ("legal-aid", "Legal Aid & Citizen Rights", "कानूनी सहायता एवं अधिकार", "NALSA free legal aid, RTI guidance, and consumer protection.", "NALSA निःशुल्क कानूनी सहायता, RTI और नागरिक अधिकार।", "Scale", 8),
    ]
    cat_map: dict[str, Category] = {}
    for slug, n_en, n_hi, d_en, d_hi, icon, order in categories_data:
        c = Category(slug=slug, name_en=n_en, name_hi=n_hi, description_en=d_en, description_hi=d_hi, icon_name=icon, sort_order=order)
        db.add(c)
        db.flush()
        cat_map[slug] = c

    # 4. Official Sources
    sources_data = [
        ("pmkisan", "Ministry of Agriculture & Farmers Welfare (PM-KISAN)", "pmkisan.gov.in", "https://pmkisan.gov.in", "central_ministry"),
        ("nsap", "Ministry of Rural Development (NSAP)", "nsap.dord.gov.in", "https://nsap.dord.gov.in", "central_ministry"),
        ("nsp", "National Scholarship Portal (MeitY / MoE)", "scholarships.gov.in", "https://scholarships.gov.in", "central_ministry"),
        ("pmjay", "National Health Authority (Ayushman Bharat PM-JAY)", "pmjay.gov.in", "https://beneficiary.nha.gov.in", "statutory_body"),
        ("nfsa", "Department of Food & Public Distribution (NFSA / ONORC)", "nfsa.gov.in", "https://nfsa.gov.in", "central_ministry"),
        ("nrega", "Ministry of Rural Development (MGNREGA)", "nrega.nic.in", "https://nrega.nic.in", "central_ministry"),
        ("eshram", "Ministry of Labour & Employment (e-Shram)", "eshram.gov.in", "https://eshram.gov.in", "central_ministry"),
        ("vishwakarma", "Ministry of MSME (PM Vishwakarma)", "pmvishwakarma.gov.in", "https://pmvishwakarma.gov.in", "central_ministry"),
        ("pmayg", "Ministry of Rural Development (PMAY-G)", "pmayg.nic.in", "https://pmayg.nic.in", "central_ministry"),
        ("pmmvy", "Ministry of Women & Child Development (PMMVY)", "pmmvy.wcd.gov.in", "https://pmmvy.wcd.gov.in", "central_ministry"),
        ("cpgrams", "DARPG (CPGRAMS Public Grievance Portal)", "pgportal.gov.in", "https://pgportal.gov.in", "central_ministry"),
        ("nalsa", "National Legal Services Authority (NALSA)", "nalsa.gov.in", "https://nalsa.gov.in", "statutory_body"),
        ("india", "National Portal of India (NIC)", "india.gov.in", "https://www.india.gov.in", "central_ministry"),
        ("up_scholarship", "Social Welfare Dept, Govt. of Uttar Pradesh", "scholarship.up.gov.in", "https://scholarship.up.gov.in", "state_dept"),
        ("mahadbt", "Govt. of Maharashtra (MahaDBT)", "mahadbt.maharashtra.gov.in", "https://mahadbt.maharashtra.gov.in", "state_dept"),
    ]
    src_map: dict[str, OfficialSource] = {}
    for key, pub, dom, url, stype in sources_data:
        s = OfficialSource(publisher_name=pub, domain=dom, base_url=url, source_type=stype, last_checked_at=now)
        db.add(s)
        db.flush()
        src_map[key] = s

    # 5. Verified Government Schemes
    schemes_data = [
        {
            "slug": "pm-kisan-samman-nidhi",
            "category": "agriculture",
            "type": "central",
            "dept": "Department of Agriculture & Farmers Welfare, Govt. of India",
            "url": "https://pmkisan.gov.in",
            "source": "pmkisan",
            "target": "farmers",
            "featured": True,
            "state": None,
            "title_en": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
            "title_hi": "प्रधानमंत्री किसान सम्मान निधि (PM-KISAN)",
            "summary_en": "Income support of Rs. 6,000 per year in three equal 4-monthly installments of Rs. 2,000 to eligible landholding farmer families via Direct Benefit Transfer (DBT).",
            "summary_hi": "पात्र भूमिधारक किसान परिवारों को प्रत्यक्ष लाभ अंतरण (DBT) के माध्यम से तीन बराबर चार-मासिक किस्तों में ₹6,000 प्रति वर्ष की आय सहायता।",
            "benefits_en": "Rs. 6,000 per year transferred directly into Aadhaar-seeded bank accounts.",
            "benefits_hi": "आधार-सीडेड बैंक खाते में सीधे ₹6,000 प्रति वर्ष।",
            "elig_en": "Landholding farmer families with cultivable landholding in their name as per state land records, subject to exclusion criteria (institutional landholders, income tax payers, constitutional post holders excluded).",
            "elig_hi": "राज्य भूमि अभिलेखों के अनुसार कृषि योग्य भूमि वाले किसान परिवार (आयकरदाता व उच्च संवैधानिक पद धारक अपात्र)।",
            "proc_en": "1. Visit pmkisan.gov.in or nearest CSC. 2. Complete New Farmer Registration. 3. Ensure e-KYC, Land Seeding, and Aadhaar Bank Seeding (NPCI DBT) are verified.",
            "proc_hi": "1. pmkisan.gov.in या नजदीकी CSC केंद्र पर जाएं। 2. किसान पंजीकरण करें। 3. e-KYC, भूमि सत्यापन (Land Seeding) और बैंक आधार सीडिंग सुनिश्चित करें।",
            "rules": [
                ("is_landholding_farmer", "Cultivable landholding family in state revenue records", "राज्य राजस्व रिकॉर्ड में कृषि भूमि धारक परिवार", "bool", {"expected": True}),
                ("income_tax_payer", "Must NOT be an income tax payer in last assessment year", "पिछले वर्ष आयकर दाता न हों", "bool", {"expected": False}),
            ],
            "docs": [
                ("Land Ownership Record (Khatauni / RoR)", "भूमि स्वामित्व अभिलेख (खतौनी)", "State Revenue Department / Tehsil"),
                ("Aadhaar Card (for e-KYC & DBT validation)", "आधार कार्ड (e-KYC व DBT सत्यापन हेतु)", "UIDAI"),
                ("Aadhaar-seeded Bank Account Passbook", "आधार-सीडेड बैंक खाता पासबुक", "Scheduled Commercial / Rural Bank"),
            ],
        },
        {
            "slug": "nsap-old-age-pension-ignoaps",
            "category": "pensions",
            "type": "central",
            "dept": "Ministry of Rural Development (NSAP) & State Social Welfare Departments",
            "url": "https://nsap.dord.gov.in",
            "source": "nsap",
            "target": "senior_citizens",
            "featured": True,
            "state": None,
            "title_en": "Indira Gandhi National Old Age Pension Scheme (IGNOAPS)",
            "title_hi": "इंदिरा गांधी राष्ट्रीय वृद्धावस्था पेंशन योजना (IGNOAPS)",
            "summary_en": "Monthly social security pension for senior citizens aged 60 years and above belonging to Below Poverty Line (BPL) households, often topped up by State Governments.",
            "summary_hi": "गरीबी रेखा से नीचे (BPL) के परिवारों के 60 वर्ष या उससे अधिक आयु के वरिष्ठ नागरिकों के लिए मासिक सामाजिक सुरक्षा पेंशन।",
            "benefits_en": "Central assistance of Rs. 200/month (ages 60-79) and Rs. 500/month (age 80+), plus applicable State top-up amounts.",
            "benefits_hi": "60-79 वर्ष के लिए ₹200/माह और 80+ वर्ष के लिए ₹500/माह केंद्रीय सहायता (तथा राज्य सरकार का अतिरिक्त अंश)।",
            "elig_en": "Citizen aged 60 years or older belonging to a household listed under BPL criteria as notified by the State/UT.",
            "elig_hi": "आयु 60 वर्ष या अधिक तथा राज्य/केंद्र शासित प्रदेश की BPL सूची में सम्मिलित परिवार।",
            "proc_en": "Apply through your State Social Welfare / e-District portal or Gram Panchayat / Urban Local Body office. Track status at nsap.nic.in.",
            "proc_hi": "अपने राज्य के समाज कल्याण / ई-डिस्ट्रिक्ट पोर्टल या ग्राम पंचायत / नगर निकाय कार्यालय में आवेदन करें। nsap.nic.in पर स्थिति देखें।",
            "rules": [
                ("age_min", "Age 60 years or above", "आयु 60 वर्ष या उससे अधिक", "gte", {"min": 60}),
                ("bpl_household", "Belongs to BPL household category", "BPL श्रेणी परिवार से संबंधित", "bool", {"expected": True}),
            ],
            "docs": [
                ("Age Proof (Birth / School / Voter / Govt ID)", "आयु प्रमाण पत्र", "Competent Authority"),
                ("BPL Ration Card / Income Certificate", "BPL राशन कार्ड / आय प्रमाण पत्र", "Food / Revenue Department"),
                ("Aadhaar-seeded Bank Passbook", "आधार-सीडेड बैंक पासबुक", "Bank"),
            ],
        },
        {
            "slug": "national-scholarship-portal-nsp",
            "category": "education",
            "type": "central",
            "dept": "Ministry of Electronics & IT / Participating Central Ministries",
            "url": "https://scholarships.gov.in",
            "source": "nsp",
            "target": "students",
            "featured": True,
            "state": None,
            "title_en": "National Scholarship Portal (NSP) — Central Scholarships",
            "title_hi": "राष्ट्रीय छात्रवृत्ति पोर्टल (NSP) — केंद्रीय छात्रवृत्तियां",
            "summary_en": "Single-window portal for Pre-Matric, Post-Matric, and Merit-cum-Means scholarships for SC, ST, OBC, Minority, EWS, and Persons with Disabilities students.",
            "summary_hi": "SC, ST, OBC, अल्पसंख्यक, EWS एवं दिव्यांग छात्रों के लिए प्री-मैट्रिक, पोस्ट-मैट्रिक और मेरिट-कम-मीन्स छात्रवृत्ति का एकीकृत पोर्टल।",
            "benefits_en": "Tuition fee reimbursement and maintenance allowance transferred via DBT based on scheme norms.",
            "benefits_hi": "योजना मानकों के अनुसार DBT के माध्यम से शिक्षण शुल्क प्रतिपूर्ति और भरण-पोषण भत्ता।",
            "elig_en": "Students enrolled in recognized institutions meeting category, academic marks (typically 50%+ for renewal/merit), and family income limits specified by the respective Ministry scheme.",
            "elig_hi": "मान्यता प्राप्त संस्थानों में अध्ययनरत छात्र जो संबंधित मंत्रालय की श्रेणी, अंक और पारिवारिक आय सीमा को पूरा करते हों।",
            "proc_en": "1. Complete One Time Registration (OTR) on scholarships.gov.in. 2. Submit scheme application. 3. Ensure verification by Institute Nodal Officer (INO) and District/State officer.",
            "proc_hi": "1. scholarships.gov.in पर OTR पंजीकरण करें। 2. छात्रवृत्ति फॉर्म भरें। 3. संस्थान नोडल अधिकारी (INO) द्वारा सत्यापन कराएं।",
            "rules": [
                ("is_student", "Enrolled in recognized school/college/university", "मान्यता प्राप्त शैक्षणिक संस्थान में नामांकित", "bool", {"expected": True}),
                ("annual_family_income_max", "Annual family income within scheme limit (commonly Rs. 1L - 2.5L depending on scheme)", "वार्षिक पारिवारिक आय योजना सीमा के भीतर", "lte", {"max": 250000}),
            ],
            "docs": [
                ("OTR Reference & Bonafide Student Certificate", "OTR संदर्भ और बोनाफाइड प्रमाण पत्र", "School / College"),
                ("Valid Income & Caste/Category Certificate", "वैध आय एवं जाति प्रमाण पत्र", "Tehsildar / e-District"),
                ("Previous Year Marksheet & Fee Receipt", "पिछले वर्ष की अंकतालिका और शुल्क रसीद", "Institution / Board"),
            ],
        },
        {
            "slug": "ayushman-bharat-pmjay",
            "category": "healthcare",
            "type": "central",
            "dept": "National Health Authority (NHA), Ministry of Health & Family Welfare",
            "url": "https://beneficiary.nha.gov.in",
            "source": "pmjay",
            "target": "families",
            "featured": True,
            "state": None,
            "title_en": "Ayushman Bharat — Pradhan Mantri Jan Arogya Yojana (AB PM-JAY)",
            "title_hi": "आयुष्मान भारत — प्रधानमंत्री जन आरोग्य योजना (AB PM-JAY)",
            "summary_en": "Cashless health cover of up to Rs. 5 lakh per family per year for secondary and tertiary hospitalization across empanelled public and private hospitals, plus cover for senior citizens aged 70+.",
            "summary_hi": "पात्र परिवारों को सूचीबद्ध सरकारी व निजी अस्पतालों में प्रति परिवार प्रति वर्ष ₹5 लाख तक का कैशलेस उपचार बीमा (70+ वरिष्ठ नागरिकों सहित)।",
            "benefits_en": "Up to Rs. 5,00,000 per family per year cashless hospitalization cover.",
            "benefits_hi": "प्रति वर्ष प्रति परिवार ₹5,00,000 तक का कैशलेस अस्पताल उपचार।",
            "elig_en": "Eligible SECC-2011 / state-converged families, Antyodaya/NFSA categories in participating states, and all senior citizens aged 70 years and above under Vaya Vandana extension.",
            "elig_hi": "SECC-2011 / राज्य-समेकित पात्र परिवार एवं 70 वर्ष या अधिक आयु के सभी वरिष्ठ नागरिक।",
            "proc_en": "Check eligibility and generate Ayushman Card via https://beneficiary.nha.gov.in or nearest Ayushman Mitra at an empanelled hospital.",
            "proc_hi": "https://beneficiary.nha.gov.in पर पात्रता जांचें और ई-केवाईसी द्वारा आयुष्मान कार्ड डाउनलोड करें।",
            "rules": [
                ("resident_of_india", "Indian resident in SECC/eligible list or senior citizen aged 70+", "पात्र सूची में शामिल भारतीय परिवार अथवा 70+ वरिष्ठ नागरिक", "bool", {"expected": True}),
            ],
            "docs": [
                ("Ration Card / Family ID", "राशन कार्ड / परिवार पहचान पत्र", "Food & Civil Supplies Dept"),
                ("Aadhaar Card for e-KYC", "e-KYC हेतु आधार कार्ड", "UIDAI"),
            ],
        },
        {
            "slug": "one-nation-one-ration-card-nfsa",
            "category": "food-ration",
            "type": "central",
            "dept": "Department of Food & Public Distribution, Govt. of India",
            "url": "https://nfsa.gov.in",
            "source": "nfsa",
            "target": "families",
            "featured": True,
            "state": None,
            "title_en": "NFSA & One Nation One Ration Card (ONORC)",
            "title_hi": "राष्ट्रीय खाद्य सुरक्षा एवं वन नेशन वन राशन कार्ड (ONORC)",
            "summary_en": "Enables NFSA ration card beneficiaries (AAY / Priority Households) to lift entitled foodgrains from any Fair Price Shop across India using biometric authentication.",
            "summary_hi": "NFSA राशन कार्ड लाभार्थियों को देश की किसी भी सरकारी राशन दुकान से बायोमेट्रिक सत्यापन द्वारा खाद्यान्न प्राप्त करने की सुविधा।",
            "benefits_en": "Subsidized/free foodgrains under NFSA across all States/UTs without transferring the ration card.",
            "benefits_hi": "राशन कार्ड स्थानांतरित किए बिना पूरे भारत में खाद्यान्न पोर्टेबिलिटी।",
            "elig_en": "Active NFSA Priority Household (PHH) or Antyodaya Anna Yojana (AAY) ration card holders with Aadhaar seeding and completed e-KYC.",
            "elig_hi": "सक्रिय NFSA (PHH/AAY) राशन कार्ड धारक जिनका आधार सीडिंग व e-KYC पूर्ण हो।",
            "proc_en": "Verify card seeding on nfsa.gov.in or Mera Ration portal/app. Complete e-KYC at any Fair Price Shop if pending.",
            "proc_hi": "nfsa.gov.in पर राशन कार्ड स्थिति जांचें और आवश्यकता होने पर राशन दुकान पर e-KYC कराएं।",
            "rules": [
                ("nfsa_cardholder", "Active PHH or AAY ration card under NFSA", "NFSA के अंतर्गत सक्रिय राशन कार्ड", "bool", {"expected": True}),
            ],
            "docs": [
                ("NFSA Ration Card Number", "NFSA राशन कार्ड संख्या", "State Food & Civil Supplies Dept"),
                ("Aadhaar e-KYC of family members", "परिवार के सदस्यों की आधार e-KYC", "FPS / UIDAI"),
            ],
        },
        {
            "slug": "mgnrega-rural-employment",
            "category": "employment",
            "type": "central",
            "dept": "Ministry of Rural Development, Govt. of India",
            "url": "https://nrega.nic.in",
            "source": "nrega",
            "target": "workers",
            "featured": True,
            "state": None,
            "title_en": "Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA)",
            "title_hi": "महात्मा गांधी राष्ट्रीय ग्रामीण रोजगार गारंटी अधिनियम (MGNREGA)",
            "summary_en": "Legal guarantee of at least 100 days of wage employment per financial year to rural households whose adult members volunteer to do unskilled manual work.",
            "summary_hi": "ग्रामीण परिवारों के वयस्क सदस्यों को अकुशल शारीरिक श्रम करने पर प्रति वित्त वर्ष कम से कम 100 दिनों के रोजगार की कानूनी गारंटी।",
            "benefits_en": "State-notified daily wages credited via Aadhaar-based Payment System (ABPS) within 15 days of muster roll closure.",
            "benefits_hi": "मस्टर रोल बंद होने के 15 दिनों के भीतर ABPS के माध्यम से सीधे बैंक खाते में मजदूरी भुगतान।",
            "elig_en": "Adult members (18+) of a rural household willing to perform unskilled manual labor.",
            "elig_hi": "ग्रामीण परिवार के 18+ वर्ष के वयस्क सदस्य जो अकुशल श्रम करने के इच्छुक हों।",
            "proc_en": "Apply for a Job Card at your Gram Panchayat. Submit a written work demand receipt to trigger the 15-day work guarantee.",
            "proc_hi": "ग्राम पंचायत में जॉब कार्ड के लिए आवेदन करें और कार्य की मांग की लिखित पावती प्राप्त करें।",
            "rules": [
                ("rural_household", "Rural household member aged 18+", "18+ वर्ष के ग्रामीण परिवार सदस्य", "bool", {"expected": True}),
            ],
            "docs": [
                ("Residence Proof & Passport Photo for Job Card", "निवास प्रमाण और पासपोर्ट फोटो", "Gram Panchayat"),
                ("Aadhaar-seeded Bank Account (ABPS)", "आधार-सीडेड बैंक खाता", "Bank"),
            ],
        },
        {
            "slug": "pm-vishwakarma-artisans",
            "category": "employment",
            "type": "central",
            "dept": "Ministry of Micro, Small and Medium Enterprises (MSME)",
            "url": "https://pmvishwakarma.gov.in",
            "source": "vishwakarma",
            "target": "workers",
            "featured": False,
            "state": None,
            "title_en": "PM Vishwakarma Scheme for Traditional Artisans",
            "title_hi": "पीएम विश्वकर्मा योजना (पारंपरिक कारीगर एवं शिल्पकार)",
            "summary_en": "End-to-end support to traditional artisans across 18 trades including skill training, toolkit incentive (Rs. 15,000), and collateral-free enterprise credit.",
            "summary_hi": "18 पारंपरिक व्यवसायों से जुड़े कारीगरों को कौशल प्रशिक्षण, ₹15,000 टूलकिट प्रोत्साहन और बिना गारंटी ऋण सहायता।",
            "benefits_en": "Recognition certificate/ID, Rs. 500/day training stipend, Rs. 15,000 toolkit e-voucher, and concessional loans at 5% interest.",
            "benefits_hi": "प्रमाणपत्र व पहचान पत्र, ₹500/दिन प्रशिक्षण भत्ता, ₹15,000 टूलकिट वाउचर और 5% ब्याज पर ऋण।",
            "elig_en": "Self-employed artisans/craftspeople aged 18+ working with hands and tools in 18 notified trades (unorganized sector, no govt employee in family).",
            "elig_hi": "18 अधिसूचित पारंपरिक व्यवसायों में कार्यरत 18+ वर्ष के स्व-रोजगार कारीगर।",
            "proc_en": "Register via nearest CSC on pmvishwakarma.gov.in followed by 3-step verification (Gram Panchayat/ULB, District Committee, Screening Committee).",
            "proc_hi": "नजदीकी CSC केंद्र से pmvishwakarma.gov.in पर पंजीकरण कराएं।",
            "rules": [
                ("age_min", "Age 18 years or above in notified artisan trade", "18+ वर्ष आयु व अधिसूचित कारीगर व्यवसाय", "gte", {"min": 18}),
            ],
            "docs": [
                ("Aadhaar Card & Mobile Number", "आधार कार्ड व मोबाइल नंबर", "UIDAI"),
                ("Bank Account Details", "बैंक खाता विवरण", "Bank"),
            ],
        },
        {
            "slug": "eshram-unorganised-workers",
            "category": "employment",
            "type": "central",
            "dept": "Ministry of Labour & Employment",
            "url": "https://eshram.gov.in",
            "source": "eshram",
            "target": "workers",
            "featured": False,
            "state": None,
            "title_en": "e-Shram National Database for Unorganised Workers",
            "title_hi": "ई-श्रम पोर्टल (असंगठित श्रमिक पंजीकरण)",
            "summary_en": "Universal Account Number (UAN) registration for unorganised workers (migrants, gig workers, domestic/construction workers) linking social security & accidental cover.",
            "summary_hi": "असंगठित क्षेत्र के श्रमिकों (प्रवासी, गिग, निर्माण एवं घरेलू कामगार) के लिए UAN पंजीकरण व सामाजिक सुरक्षा जुड़ाव।",
            "benefits_en": "12-digit UAN card and integration with social welfare and PMSBY accidental insurance schemes.",
            "benefits_hi": "12-अंकीय UAN कार्ड और सामाजिक सुरक्षा योजनाओं से जुड़ाव।",
            "elig_en": "Unorganised sector workers aged 16-59 years who are not members of EPFO/ESIC or income tax payers.",
            "elig_hi": "16-59 वर्ष के असंगठित श्रमिक जो EPFO/ESIC सदस्य या आयकरदाता न हों।",
            "proc_en": "Self-register on eshram.gov.in or via CSC using Aadhaar-linked mobile number and bank details.",
            "proc_hi": "eshram.gov.in या CSC केंद्र पर आधार-लिंक्ड मोबाइल से निःशुल्क पंजीकरण करें।",
            "rules": [
                ("age_range", "Age between 16 and 59 years", "आयु 16 से 59 वर्ष के बीच", "gte", {"min": 16}),
            ],
            "docs": [
                ("Aadhaar-linked Mobile Number", "आधार से जुड़ा मोबाइल नंबर", "UIDAI"),
                ("Active Bank Account Details", "सक्रिय बैंक खाता विवरण", "Bank"),
            ],
        },
        {
            "slug": "pm-matru-vandana-yojana",
            "category": "healthcare",
            "type": "central",
            "dept": "Ministry of Women & Child Development",
            "url": "https://pmmvy.wcd.gov.in",
            "source": "pmmvy",
            "target": "women",
            "featured": False,
            "state": None,
            "title_en": "Pradhan Mantri Matru Vandana Yojana (PMMVY 2.0)",
            "title_hi": "प्रधानमंत्री मातृ वंदना योजना (PMMVY 2.0)",
            "summary_en": "Maternity benefit cash incentive for pregnant women and lactating mothers for the first child (Rs. 5,000) and second girl child (Rs. 6,000).",
            "summary_hi": "गर्भवती महिलाओं और स्तनपान कराने वाली माताओं को पहले बच्चे के लिए ₹5,000 और दूसरी बालिका के लिए ₹6,000 की मातृत्व सहायता।",
            "benefits_en": "Direct Benefit Transfer of Rs. 5,000 (1st child) / Rs. 6,000 (2nd girl child) in installments.",
            "benefits_hi": "किस्तों में ₹5,000 (प्रथम संतान) / ₹6,000 (द्वितीय बालिका) की DBT सहायता।",
            "elig_en": "Socially/economically disadvantaged pregnant women & lactating mothers aged 19+ satisfying prescribed health & immunization milestones.",
            "elig_hi": "19+ वर्ष की पात्र गर्भवती महिलाएं जो निर्धारित स्वास्थ्य व टीकाकरण मानदंड पूरा करती हों।",
            "proc_en": "Register via Anganwadi Centre / ASHA worker or pmmvy.wcd.gov.in with MCP card.",
            "proc_hi": "आंगनवाड़ी केंद्र / आशा कार्यकर्ता या pmmvy.wcd.gov.in के माध्यम से पंजीकरण करें।",
            "rules": [
                ("pregnant_or_lactating", "Pregnant woman or lactating mother (age 19+)", "गर्भवती या स्तनपान कराने वाली माता (19+ वर्ष)", "bool", {"expected": True}),
            ],
            "docs": [
                ("MCP (Mother & Child Protection) Card", "मातृ एवं शिशु सुरक्षा (MCP) कार्ड", "Health Centre / Anganwadi"),
                ("Aadhaar-seeded Bank Account", "आधार-सीडेड बैंक खाता", "Bank"),
            ],
        },
        {
            "slug": "cpgrams-public-grievance",
            "category": "civic-grievance",
            "type": "central",
            "dept": "Department of Administrative Reforms & Public Grievances (DARPG)",
            "url": "https://pgportal.gov.in",
            "source": "cpgrams",
            "target": "all_citizens",
            "featured": True,
            "state": None,
            "title_en": "CPGRAMS — Centralized Public Grievance Redress & Monitoring System",
            "title_hi": "CPGRAMS — केंद्रीकृत लोक शिकायत निवारण एवं निगरानी प्रणाली",
            "summary_en": "24x7 official online platform for citizens to lodge grievances against Central Ministries, Departments, and Organizations, with tracking and appeal options.",
            "summary_hi": "केंद्रीय मंत्रालयों व विभागों से संबंधित शिकायतों को ऑनलाइन दर्ज करने और ट्रैक करने का आधिकारिक मंच।",
            "benefits_en": "Unique Registration Number, time-bound escalation, and Appellate Authority review if unsatisfied.",
            "benefits_hi": "पंजीकरण संख्या द्वारा ऑनलाइन ट्रैकिंग और असंतुष्ट होने पर अपीलीय अधिकारी समीक्षा।",
            "elig_en": "Any Indian citizen facing unresolved administrative delay or service deficiency with Central authorities (excludes sub-judice / RTI / personal service disputes).",
            "elig_hi": "केंद्रीय विभागों से संबंधित प्रशासनिक देरी या सेवा समस्या से पीड़ित कोई भी भारतीय नागरिक।",
            "proc_en": "Register on pgportal.gov.in, select Ministry/Department, attach supporting PDF (not Aadhaar/OTP), and track via Registration ID.",
            "proc_hi": "pgportal.gov.in पर पंजीकरण करें, संबंधित मंत्रालय चुनें और संक्षिप्त विवरण व दस्तावेज अपलोड करें।",
            "rules": [
                ("citizen_grievance", "Unresolved public service issue with a Central department", "केंद्रीय विभाग से संबंधित अनसुलझी शिकायत", "bool", {"expected": True}),
            ],
            "docs": [
                ("Prior Application / Reference Copy", "पूर्व आवेदन या संदर्भ संख्या की प्रति", "Applicant"),
                ("Supporting Evidence PDF (without sensitive PINs)", "सहायक दस्तावेज (PDF)", "Applicant"),
            ],
        },
        {
            "slug": "nalsa-free-legal-aid",
            "category": "legal-aid",
            "type": "central",
            "dept": "National Legal Services Authority (NALSA)",
            "url": "https://nalsa.gov.in",
            "source": "nalsa",
            "target": "all_citizens",
            "featured": False,
            "state": None,
            "title_en": "NALSA Free Legal Aid & Lok Adalat Services",
            "title_hi": "NALSA निःशुल्क विधिक सहायता एवं लोक अदालत सेवाएं",
            "summary_en": "Free legal representation, legal advice, and payment of court fees/process charges under Section 12 of the Legal Services Authorities Act, 1987.",
            "summary_hi": "विधिक सेवा प्राधिकरण अधिनियम 1987 की धारा 12 के तहत पात्र नागरिकों को निःशुल्क वकील, कानूनी सलाह और कोर्ट फीस सहायता।",
            "benefits_en": "Free advocate, drafting of petitions, and exemption from court fees for eligible persons.",
            "benefits_hi": "पात्र व्यक्तियों को निःशुल्क अधिवक्ता, याचिका प्रारूपण और न्यायालय शुल्क में छूट।",
            "elig_en": "Women, children, SC/ST members, industrial workmen, victims of trafficking/disaster, persons with disabilities, persons in custody, and individuals below State annual income threshold.",
            "elig_hi": "महिलाएं, बच्चे, SC/ST सदस्य, दिव्यांगजन, औद्योगिक श्रमिक तथा राज्य द्वारा निर्धारित आय सीमा से कम आय वाले नागरिक।",
            "proc_en": "Apply online at nalsa.gov.in (LSMS), call Helpline 15100, or visit your District Legal Services Authority (DLSA) at the District Court.",
            "proc_hi": "nalsa.gov.in पर ऑनलाइन आवेदन करें, हेल्पलाइन 15100 पर कॉल करें या जिला विधिक सेवा प्राधिकरण (DLSA) से संपर्क करें।",
            "rules": [
                ("section_12_eligible", "Eligible under Section 12 LSA Act (Woman/Child/SC/ST/Disabled/Low-Income)", "विधिक सेवा अधिनियम धारा 12 के अंतर्गत पात्र", "bool", {"expected": True}),
            ],
            "docs": [
                ("Identity Proof & Category / Income Certificate", "पहचान पत्र एवं श्रेणी/आय प्रमाण पत्र", "Competent Authority"),
                ("Brief Summary or Copy of Case Notice", "मामले का संक्षिप्त विवरण या नोटिस प्रति", "Applicant / Court"),
            ],
        },
        {
            "slug": "up-postmatric-scholarship",
            "category": "education",
            "type": "state",
            "dept": "Social Welfare Department, Government of Uttar Pradesh",
            "url": "https://scholarship.up.gov.in",
            "source": "up_scholarship",
            "target": "students",
            "featured": False,
            "state": "UP",
            "title_en": "Uttar Pradesh Scholarship & Fee Reimbursement Scheme",
            "title_hi": "उत्तर प्रदेश छात्रवृत्ति एवं शुल्क प्रतिपूर्ति योजना",
            "summary_en": "State-verified pre-matric and post-matric scholarship and fee reimbursement for Uttar Pradesh domicile students studying in recognized institutions.",
            "summary_hi": "उत्तर प्रदेश के मूल निवासी छात्रों के लिए प्री-मैट्रिक व दशमोत्तर छात्रवृत्ति तथा शुल्क प्रतिपूर्ति योजना।",
            "benefits_en": "Maintenance scholarship and tuition fee reimbursement via PFMS/NPCI DBT.",
            "benefits_hi": "PFMS/NPCI DBT के माध्यम से छात्रवृत्ति और शुल्क प्रतिपूर्ति।",
            "elig_en": "Domicile of Uttar Pradesh enrolled in recognized school/college with family annual income within category threshold (Rs. 2L for General/OBC/Minority; Rs. 2.5L for SC/ST).",
            "elig_hi": "उत्तर प्रदेश के मूल निवासी छात्र जिनकी पारिवारिक आय निर्धारित सीमा (₹2 लाख / SC-ST ₹2.5 लाख) के भीतर हो।",
            "proc_en": "Apply on scholarship.up.gov.in, lock form, submit hard copy with enclosures to your institution for forwarding to District Welfare Officer.",
            "proc_hi": "scholarship.up.gov.in पर ऑनलाइन आवेदन कर हार्ड कॉपी संस्थान में जमा करें।",
            "rules": [
                ("state_domicile", "Domicile of Uttar Pradesh", "उत्तर प्रदेश का मूल निवासी", "eq", {"state": "UP"}),
                ("annual_family_income_max", "Family annual income <= Rs. 2,50,000", "वार्षिक पारिवारिक आय ₹2,50,000 तक", "lte", {"max": 250000}),
            ],
            "docs": [
                ("UP Domicile Certificate", "उत्तर प्रदेश निवास प्रमाण पत्र", "e-District UP"),
                ("Income & Caste Certificate (e-District verified)", "आय एवं जाति प्रमाण पत्र", "e-District UP"),
                ("Fee Receipt & Previous Marksheet", "शुल्क रसीद व अंकतालिका", "Institution"),
            ],
        },
        {
            "slug": "mahadbt-maharashtra-scholarships",
            "category": "education",
            "type": "state",
            "dept": "Government of Maharashtra (Aaple Sarkar DBT)",
            "url": "https://mahadbt.maharashtra.gov.in",
            "source": "mahadbt",
            "target": "students",
            "featured": False,
            "state": "MH",
            "title_en": "MahaDBT — Maharashtra State Scholarship & Welfare Portal",
            "title_hi": "महाडीबीटी (MahaDBT) — महाराष्ट्र राज्य छात्रवृत्ति पोर्टल",
            "summary_en": "State-verified Direct Benefit Transfer portal for Maharashtra students applying across Social Justice, Tribal, OBC/VJNT, and Higher Education scholarships.",
            "summary_hi": "महाराष्ट्र के छात्रों के लिए सामाजिक न्याय, आदिवासी, OBC एवं उच्च शिक्षा छात्रवृत्तियों हेतु राज्य DBT पोर्टल।",
            "benefits_en": "Direct transfer of tuition fees, exam fees, and maintenance allowance to Aadhaar-linked bank accounts.",
            "benefits_hi": "आधार-लिंक्ड बैंक खाते में शिक्षण व परीक्षा शुल्क एवं निर्वाह भत्ता।",
            "elig_en": "Maharashtra domicile students enrolled in recognized courses meeting department-specific income and attendance criteria.",
            "elig_hi": "मान्यता प्राप्त पाठ्यक्रमों में नामांकित महाराष्ट्र के मूल निवासी छात्र।",
            "proc_en": "Register on mahadbt.maharashtra.gov.in, link Aadhaar-seeded bank account, select eligible scheme, and track college/desk verification.",
            "proc_hi": "mahadbt.maharashtra.gov.in पर पंजीकरण करें और आधार-सीडेड बैंक खाता जोड़ें।",
            "rules": [
                ("state_domicile", "Domicile of Maharashtra", "महाराष्ट्र का मूल निवासी", "eq", {"state": "MH"}),
            ],
            "docs": [
                ("Maharashtra Domicile & Income Certificate", "महाराष्ट्र अधिवास व आय प्रमाण पत्र", "Aaple Sarkar"),
                ("CAP Allotment / Admission Receipt", "प्रवेश / CAP आवंटन रसीद", "College / DTE"),
            ],
        },
        {
            "slug": "pm-awas-yojana-gramin",
            "category": "civic-grievance",
            "type": "central",
            "dept": "Ministry of Rural Development",
            "url": "https://pmayg.nic.in",
            "source": "pmayg",
            "target": "families",
            "featured": False,
            "state": None,
            "title_en": "Pradhan Mantri Awaas Yojana — Gramin (PMAY-G)",
            "title_hi": "प्रधानमंत्री आवास योजना — ग्रामीण (PMAY-G)",
            "summary_en": "Financial assistance to houseless rural households and those living in kutcha/dilapidated houses for construction of a pucca house with basic amenities.",
            "summary_hi": "बेघर या कच्चे मकानों में रहने वाले ग्रामीण परिवारों को बुनियादी सुविधाओं के साथ पक्का मकान बनाने हेतु वित्तीय सहायता।",
            "benefits_en": "Unit assistance of Rs. 1.20 lakh in plain areas and Rs. 1.30 lakh in hilly/difficult areas, plus MGNREGA wage days.",
            "benefits_hi": "मैदानी क्षेत्रों में ₹1.20 लाख और पहाड़ी/कठिन क्षेत्रों में ₹1.30 लाख की सहायता।",
            "elig_en": "Rural households identified via SECC-2011 / Awaas+ housing deprivation parameters verified by Gram Sabha.",
            "elig_hi": "ग्राम सभा द्वारा सत्यापित SECC-2011 / आवास+ सूची के पात्र ग्रामीण परिवार।",
            "proc_en": "Check beneficiary list on pmayg.nic.in under Awaassoft Stakeholder report or contact Gram Panchayat Secretary.",
            "proc_hi": "pmayg.nic.in पर लाभार्थी सूची देखें या ग्राम पंचायत सचिव से संपर्क करें।",
            "rules": [
                ("rural_houseless_or_kutcha", "Rural household without pucca house", "पक्के मकान से वंचित ग्रामीण परिवार", "bool", {"expected": True}),
            ],
            "docs": [
                ("Aadhaar Consent & Job Card", "आधार सहमति व मनरेगा जॉब कार्ड", "Gram Panchayat"),
                ("Bank Account Passbook", "बैंक खाता पासबुक", "Bank"),
            ],
        },
    ]

    scheme_map: dict[str, Scheme] = {}
    for sdata in schemes_data:
        sc = Scheme(
            slug=sdata["slug"],
            category_id=cat_map[sdata["category"]].id,
            scheme_type=sdata["type"],
            responsible_department=sdata["dept"],
            official_application_url=sdata["url"],
            official_source_id=src_map[sdata["source"]].id,
            information_status="verified",
            target_group=sdata["target"],
            is_featured=sdata["featured"],
            last_verified_at=now,
        )
        db.add(sc)
        db.flush()
        scheme_map[sdata["slug"]] = sc

        db.add(
            SchemeVersion(
                scheme_id=sc.id,
                version_number=1,
                title_en=sdata["title_en"],
                title_hi=sdata["title_hi"],
                summary_en=sdata["summary_en"],
                summary_hi=sdata["summary_hi"],
                benefits_en=sdata["benefits_en"],
                benefits_hi=sdata["benefits_hi"],
                eligibility_summary_en=sdata["elig_en"],
                eligibility_summary_hi=sdata["elig_hi"],
                application_process_en=sdata["proc_en"],
                application_process_hi=sdata["proc_hi"],
                status="published",
                author_id=user_map["content_editor"].id,
                reviewer_id=user_map["reviewer"].id,
                approver_id=user_map["approver"].id,
                published_at=now,
            )
        )
        st_id = state_map[sdata["state"]].id if sdata["state"] else None
        db.add(
            SchemeScope(
                scheme_id=sc.id,
                is_national=(sdata["state"] is None),
                state_id=st_id,
                coverage_notes=(
                    "Verified National Central Scheme applicable across all 28 States and 8 UTs."
                    if sdata["state"] is None
                    else f"State-specific verified scheme for {state_map[sdata['state']].name_en}."
                ),
            )
        )
        for rkey, r_en, r_hi, op, val in sdata["rules"]:
            db.add(
                EligibilityRule(
                    scheme_id=sc.id,
                    rule_key=rkey,
                    rule_label_en=r_en,
                    rule_label_hi=r_hi,
                    operator=op,
                    rule_value=val,
                    is_mandatory=True,
                )
            )
        for d_en, d_hi, auth in sdata["docs"]:
            db.add(
                RequiredDocument(
                    scheme_id=sc.id,
                    document_name_en=d_en,
                    document_name_hi=d_hi,
                    issuing_authority=auth,
                    is_mandatory=True,
                )
            )

    # 6. Verified Knowledge Articles + Chunked Embeddings for RAG
    articles_data = [
        (
            "kb-pension-delay-diagnosis",
            "Resolving Old-Age, Widow & Disability Pension Delays (NSAP / State)",
            "वृद्धावस्था, विधवा और दिव्यांग पेंशन देरी का समाधान",
            "pensions",
            "nsap",
            "https://nsap.dord.gov.in",
            None,
            (
                "Social security pensions under NSAP (IGNOAPS, IGNWPS, IGNDPS) and State pension schemes can be delayed for four distinct reasons: "
                "1) Citizen-fixable: Annual Life Certificate / KYC verification missed or bank account dormant. "
                "2) Bank/Departmental action: Aadhaar not seeded in NPCI DBT mapper, or bank branch IFSC changed after bank mergers. "
                "3) Government-side delay: State or District Treasury batch release is queued; if online status shows 'Sanctioned / Payment Under Process', citizens do NOT need to visit government offices. "
                "4) Official intervention: If sanctioned payments are stuck for 60+ days without PFMS error, submit a written representation or State/CPGRAMS grievance."
            ),
            (
                "NSAP (IGNOAPS, IGNWPS, IGNDPS) तथा राज्य पेंशन योजनाओं में देरी के चार मुख्य कारण होते हैं: "
                "1) नागरिक स्तर पर सुधार: वार्षिक जीवन प्रमाण पत्र / सत्यापन न होना या बैंक खाता निष्क्रिय होना। "
                "2) बैंक/विभागीय सहायता: खाते में NPCI DBT आधार सीडिंग न होना या बैंक विलय के बाद IFSC बदलना। "
                "3) सरकारी प्रक्रिया में देरी: कोषागार से बजट जारी होने की कतार—यदि ऑनलाइन स्थिति 'Sanctioned' है तो कार्यालय जाने की आवश्यकता नहीं है। "
                "4) आधिकारिक शिकायत: 60 दिन से अधिक बिना किसी त्रुटि के भुगतान रुका हो तो लिखित प्रार्थना पत्र या जनसुनवाई/CPGRAMS पर शिकायत दर्ज करें।"
            ),
        ),
        (
            "kb-pmkisan-installment-issues",
            "Troubleshooting PM-KISAN Installment Holds, e-KYC & Land Seeding",
            "PM-KISAN किस्त रुकने, e-KYC और भूमि सत्यापन की समस्या का समाधान",
            "agriculture",
            "pmkisan",
            "https://pmkisan.gov.in",
            None,
            (
                "Under PM-KISAN, three mandatory parameters must show 'YES' in 'Know Your Status' on pmkisan.gov.in before any Rs. 2,000 installment is released: "
                "e-KYC, Land Seeding, and Aadhaar Bank Account Seeding. "
                "If e-KYC is 'No', complete OTP or biometric e-KYC on pmkisan.gov.in or a CSC (citizen-fixable). "
                "If Land Seeding is 'No', submit Khatauni/land records to the local Revenue/Agriculture office (departmental action). "
                "If Aadhaar Bank Seeding is 'No', submit an NPCI DBT consent form at your bank branch. "
                "If all three are 'Yes' and FTO Processed shows 'Yes', it is a government disbursement queue—no office visit is needed."
            ),
            (
                "PM-KISAN की ₹2,000 की किस्त जारी होने के लिए pmkisan.gov.in पर 'Know Your Status' में तीनों मानदंड 'YES' होने आवश्यक हैं: "
                "e-KYC, Land Seeding, और Aadhaar Bank Seeding। यदि e-KYC 'No' है तो पोर्टल या CSC पर ई-केवाईसी करें। "
                "यदि Land Seeding 'No' है तो तहसील/कृषि कार्यालय में खतौनी जमा करें। यदि बैंक सीडिंग 'No' है तो बैंक में NPCI DBT फॉर्म दें। "
                "तीनों 'Yes' होने पर यदि FTO Processed 'Yes' है तो भुगतान प्रतीक्षा कतार में है—कार्यालय जाने की जरूरत नहीं।"
            ),
        ),
        (
            "kb-scholarship-rejection-guide",
            "Why Scholarships Get Rejected on NSP / State Portals & How to Fix",
            "NSP एवं राज्य छात्रवृत्ति आवेदन खारिज होने के कारण व सुधार प्रक्रिया",
            "education",
            "nsp",
            "https://scholarships.gov.in",
            None,
            (
                "Scholarship rejections on scholarships.gov.in (NSP) or state portals like UP Scholarship / MahaDBT generally fall into: "
                "1) Expired or mismatching Income/Caste certificate or missing bonafide seal (citizen-fixable during defect correction window). "
                "2) Institution Nodal Officer (INO) failed to verify the application before deadline (requires college/school coordination). "
                "3) Bank account rejected by PFMS because Aadhaar is not mapped to NPCI DBT or account has transaction limits (minor account). "
                "Always read the exact defect reason inside your portal dashboard before re-applying or writing to the District Welfare Officer."
            ),
            (
                "NSP (scholarships.gov.in) या राज्य छात्रवृत्ति पोर्टल पर आवेदन खारिज होने के मुख्य कारण: "
                "1) आय/जाति प्रमाण पत्र की अवधि समाप्त होना या विवरण में अंतर। "
                "2) संस्थान नोडल अधिकारी (INO) द्वारा समय पर सत्यापन न करना। "
                "3) PFMS द्वारा बैंक खाता अस्वीकार होना (खाते में NPCI DBT सक्रिय न होना)। "
                "आवेदन सुधार विंडो खुलने पर पोर्टल पर त्रुटि कारण देखकर सही दस्तावेज अपलोड करें।"
            ),
        ),
        (
            "kb-dbt-npci-bank-validation",
            "Fixing DBT, PFMS & NPCI Aadhaar Bank Seeding Failures",
            "DBT, PFMS और NPCI आधार बैंक सीडिंग विफलता कैसे ठीक करें",
            "pensions",
            "india",
            "https://www.india.gov.in",
            None,
            (
                "Direct Benefit Transfer (DBT) payments for pensions, scholarships, PM-KISAN, and LPG subsidies use the NPCI Aadhaar Mapper, NOT just your bank account number. "
                "Even if your Aadhaar is linked for KYC, DBT fails if NPCI mapping is inactive or mapped to a closed account. "
                "Solution: Visit your active bank branch with your passbook and ask specifically for 'NPCI Aadhaar DBT Mapping / Seeding Consent Form'. "
                "Ensure your account is not dormant and does not have a KYC freeze. Never share OTPs or ATM/UPI PINs with anyone claiming to fix DBT over phone."
            ),
            (
                "पेंशन, छात्रवृत्ति व किसान निधि जैसे सभी DBT भुगतान केवल खाता संख्या से नहीं बल्कि NPCI आधार मैपर से होते हैं। "
                "यदि आपका आधार केवल KYC से जुड़ा है लेकिन NPCI DBT सक्रिय नहीं है, तो भुगतान अटक जाता है। "
                "समाधान: अपनी सक्रिय बैंक शाखा में जाकर 'NPCI Aadhaar Seeding / DBT Consent Form' जमा करें। कभी भी किसी को फोन पर OTP या PIN न बताएं।"
            ),
        ),
        (
            "kb-ration-card-onorc",
            "Ration Card e-KYC, Member Addition & ONORC Portability Guide",
            "राशन कार्ड e-KYC, सदस्य जोड़ना एवं ONORC पोर्टेबिलिटी मार्गदर्शिका",
            "food-ration",
            "nfsa",
            "https://nfsa.gov.in",
            None,
            (
                "Under One Nation One Ration Card (ONORC) and NFSA, active Priority Household and Antyodaya cardholders can collect monthly rations at any Fair Price Shop nationwide. "
                "If ration distribution is paused due to pending e-KYC, family members must complete biometric authentication on the FPS e-POS machine (citizen-fixable). "
                "For adding a newborn or newly married member, apply via your State Food & Civil Supplies or e-District portal with Birth/Marriage certificate."
            ),
            (
                "वन नेशन वन राशन कार्ड (ONORC) के तहत सक्रिय NFSA कार्डधारक देश की किसी भी राशन दुकान से अनाज ले सकते हैं। "
                "यदि e-KYC लंबित होने से राशन रुका है तो परिवार के सदस्य राशन दुकान की e-POS मशीन पर बायोमेट्रिक सत्यापन कराएं। "
                "नए सदस्य जोड़ने हेतु राज्य खाद्य पोर्टल या ई-डिस्ट्रिक्ट पर जन्म/विवाह प्रमाण पत्र के साथ आवेदन करें।"
            ),
        ),
        (
            "kb-ayushman-bharat-hospital-navigation",
            "Ayushman Bharat PM-JAY Card, Eligibility & Cashless Hospital Navigation",
            "आयुष्मान भारत PM-JAY कार्ड, पात्रता व कैशलेस अस्पताल सहायता",
            "healthcare",
            "pmjay",
            "https://beneficiary.nha.gov.in",
            None,
            (
                "Ayushman Bharat PM-JAY provides Rs. 5 lakh per family per year cashless hospitalization coverage at empanelled hospitals. "
                "Citizens can verify eligibility and complete e-KYC at https://beneficiary.nha.gov.in. Senior citizens aged 70+ are eligible for Ayushman Vaya Vandana cards regardless of income. "
                "If an empanelled hospital denies cashless admission despite an active card, contact the hospital's Ayushman Mitra desk or call the national PM-JAY helpline 14555."
            ),
            (
                "आयुष्मान भारत PM-JAY के तहत सूचीबद्ध अस्पतालों में ₹5 लाख प्रति परिवार प्रति वर्ष तक कैशलेस इलाज मिलता है। "
                "पात्रता जांचने और कार्ड बनाने के लिए https://beneficiary.nha.gov.in का उपयोग करें। 70+ वर्ष के सभी वरिष्ठ नागरिक भी इसके पात्र हैं। "
                "अस्पताल में सहायता के लिए आयुष्मान मित्र डेस्क या हेल्पलाइन 14555 पर संपर्क करें।"
            ),
        ),
        (
            "kb-mgnrega-eshram-worker-rights",
            "MGNREGA Wage Delays, Work Demand Receipts & e-Shram Support",
            "मनरेगा मजदूरी देरी, कार्य मांग पावती एवं ई-श्रम सहायता",
            "employment",
            "nrega",
            "https://nrega.nic.in",
            None,
            (
                "Under MGNREGA, rural job card holders who submit a dated work demand application are entitled to work within 15 days or unemployment allowance as per state rules. "
                "Wage delays most commonly occur due to Aadhaar Based Payment System (ABPS) seeding mismatch at the bank or Gram Rozgar Sevak muster roll upload delay. "
                "Workers in the unorganised sector can also register on eshram.gov.in for a free UAN card."
            ),
            (
                "मनरेगा के अंतर्गत लिखित कार्य मांग पावती देने के 15 दिनों के भीतर रोजगार न मिलने पर बेरोजगारी भत्ते का प्रावधान है। "
                "मजदूरी में देरी अक्सर बैंक खाते में ABPS (आधार आधारित भुगतान) सक्रिय न होने के कारण होती है। असंगठित श्रमिक eshram.gov.in पर निःशुल्क पंजीकरण कर सकते हैं।"
            ),
        ),
        (
            "kb-civic-grievance-cpgrams",
            "Filing Official Civic & Administrative Grievances via CPGRAMS & State Portals",
            "CPGRAMS व राज्य पोर्टलों पर नागरिक व प्रशासनिक शिकायत दर्ज करना",
            "civic-grievance",
            "cpgrams",
            "https://pgportal.gov.in",
            None,
            (
                "For local municipal civic issues (water supply, drainage, street lights, sanitation), first file a complaint with your Urban Local Body / Municipal Corporation portal or State CM Helpline (such as Jansunwai UP, Rajasthan Sampark, Maha Grievances). "
                "For Central ministries, railways, banking, post offices, or central PSUs, use CPGRAMS at https://pgportal.gov.in. Always keep your Registration Number to file an Appeal if closed without resolution."
            ),
            (
                "जल आपूर्ति, स्वच्छता, सड़क व स्ट्रीट लाइट जैसी स्थानीय समस्याओं के लिए पहले नगर निगम या राज्य पोर्टल (जैसे जनसुनवाई यूपी, राजस्थान संपर्क) पर शिकायत दर्ज करें। "
                "केंद्रीय मंत्रालयों, बैंक, डाक या रेलवे से संबंधित शिकायतों के लिए https://pgportal.gov.in (CPGRAMS) का उपयोग करें।"
            ),
        ),
        (
            "kb-legal-aid-nalsa-rti",
            "Free Legal Aid (NALSA) & Citizen Rights Guidance",
            "निःशुल्क कानूनी सहायता (NALSA) और नागरिक अधिकार मार्गदर्शन",
            "legal-aid",
            "nalsa",
            "https://nalsa.gov.in",
            None,
            (
                "Under Section 12 of the Legal Services Authorities Act, 1987, eligible citizens including women, children, SC/ST members, persons with disabilities, and low-income citizens can get completely free legal representation via NALSA (nalsa.gov.in), State Legal Services Authorities, or District Legal Services Authorities (DLSA). "
                "Helpline 15100 provides free legal guidance. Note: JanAdhikar provides informational navigation only, not formal legal advice."
            ),
            (
                "विधिक सेवा प्राधिकरण अधिनियम 1987 की धारा 12 के तहत महिलाएं, बच्चे, SC/ST, दिव्यांगजन व कम आय वर्ग के नागरिक NALSA (nalsa.gov.in) या जिला विधिक सेवा प्राधिकरण (DLSA) व हेल्पलाइन 15100 के माध्यम से निःशुल्क कानूनी सहायता प्राप्त कर सकते हैं।"
            ),
        ),
        (
            "kb-missing-certificates-edistrict",
            "Obtaining Missing Income, Caste, Domicile & Birth Certificates via e-District",
            "आय, जाति, निवास व जन्म प्रमाण पत्र बनवाने और सुधार की प्रक्रिया",
            "civic-grievance",
            "india",
            "https://www.india.gov.in",
            None,
            (
                "Essential citizen certificates—Income, Caste, Domicile/Residence, Birth, and Death certificates—are issued through State e-District portals or Common Service Centres (CSCs), not directly by central portals. "
                "Before applying for scholarships or pensions, check certificate validity (Income certificates typically remain valid for 6 months to 3 years depending on State rules). "
                "If a spelling error exists in an application, use a formal Document Correction Request backed by gazette/school/ID proof."
            ),
            (
                "आय, जाति, निवास, जन्म और मृत्यु प्रमाण पत्र राज्य के ई-डिस्ट्रिक्ट पोर्टल या CSC केंद्र के माध्यम से बनते हैं। "
                "छात्रवृत्ति या पेंशन आवेदन से पहले प्रमाण पत्र की वैधता अवश्य जांचें। नाम या जन्मतिथि में त्रुटि सुधार हेतु लिखित आवेदन पत्र का उपयोग करें।"
            ),
        ),
    ]

    for slug, t_en, t_hi, cat_slug, src_key, ev_url, st_code, body_en, body_hi in articles_data:
        art = KnowledgeArticle(
            slug=slug,
            title_en=t_en,
            title_hi=t_hi,
            body_en=body_en,
            body_hi=body_hi,
            jurisdiction_level="state" if st_code else "national",
            state_id=state_map[st_code].id if st_code else None,
            category_id=cat_map[cat_slug].id,
            official_source_id=src_map[src_key].id,
            evidence_url=ev_url,
            language="bilingual",
            status="published",
            version=1,
            author_id=user_map["content_editor"].id,
            reviewer_id=user_map["reviewer"].id,
            approver_id=user_map["approver"].id,
            verified_at=now,
            review_due_at=now + timedelta(days=90),
        )
        db.add(art)
        db.flush()

        emb = embedder.embed(f"{t_en} {t_hi} {body_en} {body_hi}")
        db.add(
            KnowledgeChunk(
                article_id=art.id,
                chunk_index=0,
                content_en=body_en,
                content_hi=body_hi,
                embedding=emb,
                metadata_json={"slug": slug, "category": cat_slug, "url": ev_url},
                verified_at=now,
            )
        )
        db.add(
            VerificationRecord(
                entity_type="article",
                entity_id=art.id,
                action="published",
                actor_id=user_map["approver"].id,
                notes="Baseline verified official documentation approved for public release.",
                evidence_reference=ev_url,
            )
        )

    # 7. Problem Diagnosis Workflows (9 Categories)
    problems_data = [
        (
            "pension-payment-delays",
            "pensions",
            "Pension Payment Delays",
            "पेंशन भुगतान में देरी",
            "Step-by-step diagnosis for stopped or delayed Old-Age, Widow, or Disability pensions.",
            "वृद्धावस्था, विधवा या दिव्यांग पेंशन रुकने या देरी होने पर चरणबद्ध जांच।",
            "high",
            "nsap",
            [
                (
                    "annual_kyc",
                    "Have you completed your annual Life Certificate / verification in the last 12 months?",
                    "क्या आपने पिछले 12 महीनों में अपना वार्षिक जीवन प्रमाण पत्र / सत्यापन कराया है?",
                    [
                        {"value": "no", "label_en": "No / Not sure", "label_hi": "नहीं / पता नहीं", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Complete annual digital Life Certificate (Jeevan Pramaan) or Panchayat/CSC verification first. This is citizen-fixable.", "guidance_hi": "सबसे पहले जीवन प्रमाण या नजदीकी CSC/पंचायत में वार्षिक सत्यापन पूरा करें।"},
                        {"value": "yes", "label_en": "Yes, completed", "label_hi": "हाँ, पूरा हो चुका है", "classification": "proceed", "requires_office_visit": False, "guidance_en": "Good. Proceed to check bank DBT validation below.", "guidance_hi": "अच्छा। अब नीचे बैंक DBT सत्यापन की जांच करें।"},
                    ],
                ),
                (
                    "portal_status",
                    "What does your online status show on nsap.nic.in or your State Pension portal?",
                    "nsap.nic.in या राज्य पेंशन पोर्टल पर आपकी ऑनलाइन स्थिति क्या दिख रही है?",
                    [
                        {"value": "sanctioned_pending", "label_en": "Sanctioned / Payment Under Process", "label_hi": "स्वीकृत / भुगतान प्रक्रिया में", "classification": "govt_delay", "requires_office_visit": False, "guidance_en": "Government-side treasury release delay. Do NOT visit an office unnecessarily; wait for the treasury cycle unless delayed > 60 days.", "guidance_hi": "सरकारी कोषागार से बजट जारी होने की प्रक्रिया चल रही है। अभी कार्यालय जाने की आवश्यकता नहीं है।"},
                        {"value": "bank_error", "label_en": "PFMS / Bank Account Rejected or Inactive", "label_hi": "PFMS / बैंक खाता अस्वीकृत या निष्क्रिय", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Bank assistance required: Visit your bank branch with your passbook and submit an NPCI Aadhaar DBT Seeding Consent Form.", "guidance_hi": "बैंक शाखा में पासबुक ले जाकर NPCI आधार DBT सीडिंग सहमति पत्र जमा करें।"},
                        {"value": "stopped_unknown", "label_en": "Stopped > 60 days with no clear error", "label_hi": "बिना स्पष्ट कारण 60+ दिनों से बंद", "classification": "official_intervention", "requires_office_visit": True, "guidance_en": "Official intervention needed: Generate a formal Pension Delay Grievance Letter and submit to your District Social Welfare Officer / State Portal.", "guidance_hi": "जिला समाज कल्याण अधिकारी या राज्य शिकायत पोर्टल पर लिखित शिकायत दर्ज करें।"},
                    ],
                ),
            ],
        ),
        (
            "pm-kisan-payment-issues",
            "agriculture",
            "PM-KISAN Payment Issues",
            "पीएम-किसान किस्त संबंधी समस्या",
            "Diagnose missing Rs. 2,000 installments, e-KYC pending, Land Seeding 'No', or DBT failures.",
            "₹2,000 की किस्त न आने, e-KYC, लैंड सीडिंग या बैंक त्रुटि की जांच।",
            "high",
            "pmkisan",
            [
                (
                    "three_checks",
                    "On pmkisan.gov.in ('Know Your Status'), which field shows 'NO'?",
                    "pmkisan.gov.in ('Know Your Status') में कौन-सा विकल्प 'NO' दिख रहा है?",
                    [
                        {"value": "ekyc_no", "label_en": "e-KYC Status is NO", "label_hi": "e-KYC स्टेटस NO है", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Citizen-fixable online: Complete OTP-based e-KYC directly on pmkisan.gov.in or biometric e-KYC at a CSC.", "guidance_hi": "pmkisan.gov.in पर OTP से या CSC केंद्र पर बायोमेट्रिक e-KYC तुरंत पूरी करें।"},
                        {"value": "land_no", "label_en": "Land Seeding is NO", "label_hi": "Land Seeding (भूमि सत्यापन) NO है", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Departmental verification needed: Submit your Khatauni / land record copy to your Tehsil Lekhpal/Patwari or Block Agriculture Officer.", "guidance_hi": "तहसील या ब्लॉक कृषि कार्यालय में अपनी खतौनी/भूमि रिकॉर्ड जमा कर Land Seeding अपडेट कराएं।"},
                        {"value": "aadhaar_bank_no", "label_en": "Aadhaar Bank Account Seeding is NO", "label_hi": "आधार बैंक सीडिंग NO है", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Bank assistance needed: Submit NPCI DBT Aadhaar Seeding form at your bank branch or open an India Post Payments Bank (IPPB) DBT account.", "guidance_hi": "बैंक शाखा में NPCI DBT सीडिंग फॉर्म जमा करें।"},
                        {"value": "all_yes_fto", "label_en": "All 3 are YES, FTO Processed is YES/Pending", "label_hi": "तीनों YES हैं, भुगतान प्रतीक्षा में है", "classification": "govt_delay", "requires_office_visit": False, "guidance_en": "Government disbursement cycle in progress. No office visit required; payment will credit automatically in the next release batch.", "guidance_hi": "केंद्रीय DBT भुगतान प्रक्रिया में है। किसी कार्यालय जाने की आवश्यकता नहीं है।"},
                    ],
                )
            ],
        ),
        (
            "scholarship-application-rejection",
            "education",
            "Scholarship Application Rejection",
            "छात्रवृत्ति आवेदन अस्वीकृति",
            "Identify whether rejection is due to expired certificates, college verification, or bank validation.",
            "प्रमाण पत्र, संस्थान सत्यापन या बैंक त्रुटि के कारण छात्रवृत्ति खारिज होने की जांच।",
            "medium",
            "nsp",
            [
                (
                    "rejection_stage",
                    "Where was your scholarship application rejected or marked defective?",
                    "आपका छात्रवृत्ति आवेदन किस स्तर पर अस्वीकृत या त्रुटिपूर्ण बताया गया?",
                    [
                        {"value": "document_defect", "label_en": "Marked Defective (Income/Caste/Marksheet issue)", "label_hi": "दस्तावेज त्रुटि (आय/जाति/अंकतालिका)", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Citizen-fixable: Upload valid, unexpired certificates during the portal correction window.", "guidance_hi": "सुधार विंडो के दौरान वैध व अद्यतन प्रमाण पत्र पोर्टल पर अपलोड करें।"},
                        {"value": "institute_pending", "label_en": "Not verified by School / College (INO)", "label_hi": "संस्थान (INO) द्वारा सत्यापन लंबित", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Institutional action needed: Meet your School/College Scholarship Nodal Officer with hard copy & fee receipt.", "guidance_hi": "अपने कॉलेज/स्कूल के नोडल अधिकारी से संपर्क कर ऑनलाइन सत्यापन कराएं।"},
                        {"value": "pfms_reject", "label_en": "Verified by District, rejected at PFMS/Bank", "label_hi": "जिला से स्वीकृत, PFMS/बैंक से अस्वीकृत", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Bank DBT seeding or minor-account limit issue. Request NPCI DBT mapping at your bank branch.", "guidance_hi": "बैंक शाखा में जाकर खाते की NPCI DBT सीडिंग व केवाईसी अपडेट कराएं।"},
                    ],
                )
            ],
        ),
        (
            "dbt-bank-validation-problems",
            "pensions",
            "DBT & Bank Validation Problems",
            "DBT और बैंक सत्यापन समस्याएं",
            "Resolve NPCI Aadhaar mapper issues, dormant accounts, and PFMS rejections.",
            "NPCI आधार मैपर, निष्क्रिय खाते और PFMS अस्वीकृति का समाधान।",
            "high",
            "india",
            [
                (
                    "account_state",
                    "Is your bank account active and mapped to NPCI DBT?",
                    "क्या आपका बैंक खाता सक्रिय है और NPCI DBT से मैप्ड है?",
                    [
                        {"value": "dormant", "label_en": "No transaction for 12+ months (Dormant)", "label_hi": "12+ माह से लेनदेन नहीं (निष्क्रिय)", "classification": "citizen_fixable", "requires_office_visit": True, "guidance_en": "Visit bank with passbook/KYC to reactivate account and perform one deposit/withdrawal.", "guidance_hi": "बैंक में KYC अपडेट कराकर खाता पुनः सक्रिय करें।"},
                        {"value": "not_npci", "label_en": "Account is active, but DBT still fails", "label_hi": "खाता सक्रिय है पर DBT विफल हो रहा है", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "KYC linking != DBT seeding. Submit an explicit NPCI DBT Consent Form at your bank branch.", "guidance_hi": "बैंक शाखा में जाकर स्पष्ट रूप से NPCI DBT मैपिंग फॉर्म जमा करें।"},
                    ],
                )
            ],
        ),
        (
            "missing-documentation",
            "civic-grievance",
            "Missing Documentation",
            "आवश्यक दस्तावेज़ न होना",
            "Find where and how to obtain missing Income, Caste, Domicile, or Birth certificates.",
            "आय, जाति, निवास या जन्म प्रमाण पत्र बनवाने का सही आधिकारिक चैनल।",
            "medium",
            "india",
            [
                (
                    "doc_needed",
                    "Which certificate or document is missing or outdated?",
                    "कौन-सा प्रमाण पत्र या दस्तावेज़ उपलब्ध नहीं है या पुराना है?",
                    [
                        {"value": "state_cert", "label_en": "Income / Caste / Domicile Certificate", "label_hi": "आय / जाति / निवास प्रमाण पत्र", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Apply online via your State e-District portal or nearest CSC (Common Service Centre) using self-declaration and address/identity proof.", "guidance_hi": "अपने राज्य के ई-डिस्ट्रिक्ट पोर्टल या नजदीकी CSC केंद्र से ऑनलाइन आवेदन करें।"},
                        {"value": "name_mismatch", "label_en": "Spelling / Date of Birth mismatch across records", "label_hi": "दस्तावेजों में नाम या जन्मतिथि में अंतर", "classification": "official_intervention", "requires_office_visit": True, "guidance_en": "Use our Document Correction Request letter template with supporting ID/school record to request correction from the issuing authority.", "guidance_hi": "दस्तावेज़ सुधार प्रार्थना पत्र तैयार कर संबंधित जारीकर्ता कार्यालय में जमा करें।"},
                    ],
                )
            ],
        ),
        (
            "ration-card-problems",
            "food-ration",
            "Ration Card Problems",
            "राशन कार्ड संबंधी समस्याएं",
            "Troubleshoot suspended rations, e-KYC pending, or member additions under NFSA/ONORC.",
            "राशन बंद होने, e-KYC लंबित होने या सदस्य जोड़ने की प्रक्रिया।",
            "medium",
            "nfsa",
            [
                (
                    "ration_issue",
                    "What problem are you facing with your Ration Card?",
                    "आपको अपने राशन कार्ड में क्या समस्या आ रही है?",
                    [
                        {"value": "ekyc_hold", "label_en": "Ration stopped due to pending e-KYC", "label_hi": "e-KYC के कारण राशन बंद", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Visit your Fair Price Shop (Ration Dealer) with family members for biometric e-KYC on the e-POS device.", "guidance_hi": "राशन दुकान (FPS) की e-POS मशीन पर परिवार के सदस्यों की बायोमेट्रिक e-KYC कराएं।"},
                        {"value": "deletion_error", "label_en": "Name deleted or unit missing wrongly", "label_hi": "नाम गलत तरीके से कट गया", "classification": "bank_or_dept", "requires_office_visit": True, "guidance_en": "Submit a restoration representation to the Block Supply Officer / Food Inspector via e-District or District Supply Office.", "guidance_hi": "खाद्य एवं आपूर्ति निरीक्षक या ई-डिस्ट्रिक्ट के माध्यम से नाम पुनः जोड़ने का आवेदन दें।"},
                    ],
                )
            ],
        ),
        (
            "government-application-rejection",
            "civic-grievance",
            "Government Application Rejection",
            "सरकारी आवेदन अस्वीकृति",
            "Decode rejection reasons and determine whether to correct, reapply, or file a grievance.",
            "आवेदन खारिज होने का कारण समझें और सुधार या अपील का निर्णय लें।",
            "medium",
            "cpgrams",
            [
                (
                    "rejection_reason",
                    "Was a specific rejection remark provided on the portal?",
                    "क्या पोर्टल पर अस्वीकृति का स्पष्ट कारण लिखा गया है?",
                    [
                        {"value": "incomplete_docs", "label_en": "Yes — unreadable or missing document", "label_hi": "हाँ — अस्पष्ट या अपूर्ण दस्तावेज", "classification": "citizen_fixable", "requires_office_visit": False, "guidance_en": "Citizen-fixable: Scan clear PDFs (readable seal & signature) and reapply or use the portal's defect window.", "guidance_hi": "स्पष्ट दस्तावेज स्कैन कर पुनः आवेदन या सुधार विंडो का उपयोग करें।"},
                        {"value": "unclear_arbitrary", "label_en": "No clear reason / wrongly rejected despite valid eligibility", "label_hi": "स्पष्ट कारण नहीं / पात्र होने पर भी खारिज", "classification": "official_intervention", "requires_office_visit": False, "guidance_en": "File an online grievance/appeal on your State Grievance portal or CPGRAMS (pgportal.gov.in) attaching your eligibility proof.", "guidance_hi": "पात्रता प्रमाण के साथ राज्य जनसुनवाई पोर्टल या CPGRAMS पर ऑनलाइन अपील दर्ज करें।"},
                    ],
                )
            ],
        ),
        (
            "application-status-confusion",
            "civic-grievance",
            "Application Status Confusion",
            "आवेदन स्थिति की अस्पष्टता",
            "Understand what 'Pending at Verification', 'FTO Generated', or 'Under Process' actually mean.",
            "पोर्टल पर दिखने वाले 'Pending', 'FTO Generated' या 'Under Process' का सही अर्थ समझें।",
            "low",
            "india",
            [
                (
                    "current_label",
                    "How long has your application been in its current online status?",
                    "आपका आवेदन वर्तमान ऑनलाइन स्थिति में कितने समय से है?",
                    [
                        {"value": "under_30_days", "label_en": "Under 30 days (within Citizen Charter SLA)", "label_hi": "30 दिनों से कम (सामान्य समय सीमा में)", "classification": "govt_delay", "requires_office_visit": False, "guidance_en": "Normal government processing queue. Do NOT waste time or money visiting an office; check online weekly.", "guidance_hi": "यह सामान्य सरकारी प्रक्रिया अवधि है। अभी कार्यालय जाने की आवश्यकता नहीं है; साप्ताहिक ऑनलाइन जांच करें।"},
                        {"value": "over_60_days", "label_en": "Over 60 days with zero movement", "label_hi": "60 दिनों से अधिक बिना किसी प्रगति के", "classification": "official_intervention", "requires_office_visit": False, "guidance_en": "SLA exceeded: File a polite online reminder grievance on the State portal or CPGRAMS quoting your Application Number.", "guidance_hi": "तय समय सीमा से अधिक देरी पर अपनी आवेदन संख्या के साथ ऑनलाइन शिकायत दर्ज करें।"},
                    ],
                )
            ],
        ),
        (
            "civic-service-complaints",
            "civic-grievance",
            "Civic Service Complaints",
            "नागरिक सेवा शिकायतें",
            "Navigate water, sanitation, road, streetlight, and electricity complaints without visiting the wrong office.",
            "जल, स्वच्छता, सड़क, स्ट्रीट लाइट और बिजली शिकायतों का सही निवारण चैनल।",
            "medium",
            "cpgrams",
            [
                (
                    "civic_scope",
                    "Which authority manages the civic issue?",
                    "यह नागरिक समस्या किस स्तर के विभाग से संबंधित है?",
                    [
                        {"value": "municipal", "label_en": "Water, Garbage, Drain, Streetlight, Local Road", "label_hi": "पानी, कचरा, नाली, स्ट्रीट लाइट, स्थानीय सड़क", "classification": "bank_or_dept", "requires_office_visit": False, "guidance_en": "Log the complaint on your Municipal Corporation / Swachhata / State CM Helpline portal first to generate a ticket ID.", "guidance_hi": "पहले अपने नगर निगम / राज्य सीएम हेल्पलाइन पोर्टल पर टिकट नंबर प्राप्त करें।"},
                        {"value": "central_dept", "label_en": "Post Office, Railways, Telecom, Central Bank/PSU", "label_hi": "डाकघर, रेलवे, दूरसंचार, केंद्रीय बैंक", "classification": "official_intervention", "requires_office_visit": False, "guidance_en": "Use CPGRAMS (https://pgportal.gov.in) under the exact Central Ministry for time-bound redressal.", "guidance_hi": "https://pgportal.gov.in (CPGRAMS) पर संबंधित केंद्रीय मंत्रालय चुनकर शिकायत दर्ज करें।"},
                    ],
                )
            ],
        ),
    ]

    for slug, cat_slug, t_en, t_hi, d_en, d_hi, sev, src_key, rules in problems_data:
        pt = ProblemType(
            slug=slug,
            category_id=cat_map[cat_slug].id,
            title_en=t_en,
            title_hi=t_hi,
            description_en=d_en,
            description_hi=d_hi,
            severity_default=sev,
        )
        db.add(pt)
        db.flush()
        for idx, (qkey, q_en, q_hi, opts) in enumerate(rules, start=1):
            db.add(
                DiagnosticRule(
                    problem_type_id=pt.id,
                    step_order=idx,
                    question_key=qkey,
                    question_en=q_en,
                    question_hi=q_hi,
                    options_json=opts,
                    official_source_id=src_map[src_key].id,
                )
            )

    # 8. Bilingual Document Templates (7 Templates)
    templates_data = [
        (
            "pension-delay-grievance",
            "grievance_letter",
            "pensions",
            "Pension Payment Delay Representation",
            "पेंशन भुगतान में देरी हेतु प्रार्थना पत्र",
            "To,\nThe District Social Welfare Officer / Competent Authority,\nDistrict: {{district}}, {{state}}\n\nSubject: Request for release of delayed {{scheme_name}} pension payment (Application/Sanction ID: {{application_id}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, resident of {{address}}, am a sanctioned beneficiary under {{scheme_name}} with Application/Sanction ID {{application_id}}.\n\nMy monthly pension payment has not been credited to my bank account ({{bank_name}}) for the past {{delay_months}} months despite my annual verification/KYC being completed. {{additional_details}}\n\nI kindly request your good office to verify the payment/PFMS status and arrange release of my pending pension installments at the earliest.\n\nEnclosures:\n1. Copy of Pension Sanction / Application Receipt\n2. Copy of Bank Passbook (showing recent entries)\n3. Copy of Annual Verification / Life Certificate\n\nYours faithfully,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nजिला समाज कल्याण अधिकारी / सक्षम प्राधिकारी,\nजिला: {{district}}, {{state}}\n\nविषय: {{scheme_name}} की लंबित पेंशन भुगतान जारी करने के संबंध में (आवेदन/स्वीकृति संख्या: {{application_id}})\n\nमहोदय/महोदया,\n\nसविनय निवेदन है कि मैं {{applicant_name}}, निवासी {{address}}, {{scheme_name}} का/की स्वीकृत लाभार्थी हूँ (आवेदन संख्या: {{application_id}})।\n\nमेरा वार्षिक सत्यापन पूर्ण होने के बावजूद पिछले {{delay_months}} माह से मेरी पेंशन राशि बैंक खाते ({{bank_name}}) में प्राप्त नहीं हुई है। {{additional_details}}\n\nअतः आपसे विनम्र अनुरोध है कि मेरे आवेदन व PFMS भुगतान स्थिति की जांच कर लंबित पेंशन राशि शीघ्र जारी करने की कृपा करें।\n\nसंलग्नक:\n1. पेंशन स्वीकृति / आवेदन रसीद की प्रति\n2. बैंक पासबुक की प्रति\n3. वार्षिक सत्यापन / जीवन प्रमाण पत्र की प्रति\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Applicant Full Name", "label_hi": "आवेदक का पूरा नाम", "required": True},
                {"key": "state", "label_en": "State / UT", "label_hi": "राज्य / केंद्र शासित प्रदेश", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "address", "label_en": "Village / Ward / City Address", "label_hi": "पता (ग्राम/वार्ड/शहर)", "required": True},
                {"key": "scheme_name", "label_en": "Pension Scheme Name", "label_hi": "पेंशन योजना का नाम", "required": True, "default": "Old Age / Social Security Pension"},
                {"key": "application_id", "label_en": "Pension Sanction / Application ID", "label_hi": "पेंशन स्वीकृति / आवेदन संख्या", "required": True},
                {"key": "bank_name", "label_en": "Bank Name (Do NOT enter PIN/OTP)", "label_hi": "बैंक का नाम (पिन/OTP न लिखें)", "required": True},
                {"key": "delay_months", "label_en": "Months Delayed", "label_hi": "कितने माह से देरी", "required": True, "default": "3"},
                {"key": "additional_details", "label_en": "Additional Details (optional)", "label_hi": "अतिरिक्त विवरण (वैकल्पिक)", "required": False},
            ],
            ["Pension Sanction / Registration Slip", "Bank Passbook Front Page & Last 3 Months Statement", "Life Certificate / Verification Receipt"],
        ),
        (
            "pm-kisan-correction-request",
            "application_letter",
            "agriculture",
            "PM-KISAN Land Seeding / Installment Correction Request",
            "पीएम-किसान भूमि सत्यापन / किस्त सुधार आवेदन पत्र",
            "To,\nThe Tehsildar / Block Agriculture Officer,\nDistrict: {{district}}, {{state}}\n\nSubject: Request for Land Seeding / Record Verification under PM-KISAN (Registration No: {{application_id}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, resident of {{address}}, am registered under the PM-KISAN Samman Nidhi Yojana (Registration No: {{application_id}}). My recent installments are held due to {{issue_type}}.\n\nI am enclosing my updated land record (Khatauni / RoR) and bank passbook copy. Kindly update my verification status on the PM-KISAN portal so that eligible installments may resume.\n\nAdditional Notes: {{additional_details}}\n\nYours faithfully,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nतहसीलदार / ब्लॉक कृषि अधिकारी,\nजिला: {{district}}, {{state}}\n\nविषय: पीएम-किसान सम्मान निधि में भूमि सत्यापन (Land Seeding) / सुधार हेतु आवेदन (पंजीकरण संख्या: {{application_id}})\n\nमहोदय/महोदया,\n\nमैं {{applicant_name}}, निवासी {{address}}, पीएम-किसान योजना का पंजीकृत किसान हूँ (पंजीकरण संख्या: {{application_id}})। पोर्टल पर {{issue_type}} के कारण मेरी किस्त रुकी हुई है।\n\nमैं अपनी अद्यतन खतौनी (भूमि अभिलेख) एवं बैंक पासबुक की प्रति संलग्न कर रहा/रही हूँ। कृपया पीएम-किसान पोर्टल पर मेरा विवरण सत्यापित करने की कृपा करें।\n\nअतिरिक्त विवरण: {{additional_details}}\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Farmer Name", "label_hi": "किसान का नाम", "required": True},
                {"key": "state", "label_en": "State", "label_hi": "राज्य", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "address", "label_en": "Village / Block Address", "label_hi": "ग्राम / ब्लॉक पता", "required": True},
                {"key": "application_id", "label_en": "PM-KISAN Registration No.", "label_hi": "PM-KISAN पंजीकरण संख्या", "required": True},
                {"key": "issue_type", "label_en": "Issue Shown on Portal", "label_hi": "पोर्टल पर दिख रही समस्या", "required": True, "default": "Land Seeding: No"},
                {"key": "additional_details", "label_en": "Additional Details", "label_hi": "अतिरिक्त विवरण", "required": False},
            ],
            ["PM-KISAN Status Printout", "Certified Khatauni / Land Ownership Record", "Bank Passbook Copy"],
        ),
        (
            "scholarship-reconsideration",
            "application_letter",
            "education",
            "Scholarship Verification / Reconsideration Application",
            "छात्रवृत्ति सत्यापन एवं पुनर्विचार आवेदन पत्र",
            "To,\nThe District Social Welfare Officer / Scholarship Nodal Officer,\nDistrict: {{district}}, {{state}}\n\nSubject: Request for Re-verification / Reconsideration of Scholarship Application (ID: {{application_id}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, a student of {{institution_name}} ({{course_year}}), applied for {{scheme_name}} under Application ID {{application_id}}.\n\nMy application was marked pending/rejected due to: {{issue_type}}. I have attached the corrected/verified documents for your kind review. Kindly reconsider and approve my application for disbursement.\n\nYours obediently,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nजिला समाज कल्याण अधिकारी / छात्रवृत्ति नोडल अधिकारी,\nजिला: {{district}}, {{state}}\n\nविषय: छात्रवृत्ति आवेदन के पुनः सत्यापन / पुनर्विचार हेतु प्रार्थना पत्र (आवेदन संख्या: {{application_id}})\n\nमहोदय/महोदया,\n\nमैं {{applicant_name}}, {{institution_name}} ({{course_year}}) का/की नियमित छात्र/छात्रा हूँ। मैंने {{scheme_name}} के अंतर्गत आवेदन संख्या {{application_id}} जमा किया था।\n\nमेरा आवेदन {{issue_type}} के कारण लंबित/अस्वीकृत हो गया है। मैं सभी सही व सत्यापित दस्तावेज संलग्न कर रहा/रही हूँ। कृपया मेरे आवेदन पर पुनर्विचार करने की कृपा करें।\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Student Name", "label_hi": "छात्र/छात्रा का नाम", "required": True},
                {"key": "institution_name", "label_en": "School / College Name", "label_hi": "स्कूल / कॉलेज का नाम", "required": True},
                {"key": "course_year", "label_en": "Class / Course & Year", "label_hi": "कक्षा / पाठ्यक्रम व वर्ष", "required": True},
                {"key": "scheme_name", "label_en": "Scholarship Name", "label_hi": "छात्रवृत्ति योजना", "required": True, "default": "NSP / State Scholarship"},
                {"key": "application_id", "label_en": "Application ID", "label_hi": "आवेदन संख्या", "required": True},
                {"key": "state", "label_en": "State", "label_hi": "राज्य", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "issue_type", "label_en": "Rejection / Defect Reason", "label_hi": "त्रुटि / अस्वीकृति का कारण", "required": True},
            ],
            ["Scholarship Application Printout", "Bonafide Certificate", "Valid Income & Caste Certificate", "Previous Year Marksheet"],
        ),
        (
            "dbt-bank-seeding-request",
            "request_letter",
            "pensions",
            "Bank Branch NPCI / Aadhaar DBT Seeding Request",
            "बैंक शाखा में NPCI / आधार DBT सीडिंग हेतु अनुरोध पत्र",
            "To,\nThe Branch Manager,\n{{bank_name}}, {{branch_name}}\n\nSubject: Request for Aadhaar Seeding and NPCI DBT Mapper Activation in Account No. (Last 4 digits: {{account_last4}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, hold an active savings account with your branch (account ending in {{account_last4}}). Government welfare benefits (DBT) are failing due to NPCI DBT mapper not being active on this account.\n\nI request you to map my account on the NPCI Aadhaar Mapper for receiving Direct Benefit Transfers (DBT) as per RBI/NPCI guidelines. I am submitting the signed NPCI consent form and passbook copy at the branch counter.\n\nYours faithfully,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nशाखा प्रबंधक,\n{{bank_name}}, {{branch_name}}\n\nविषय: बैंक खाते (अंतिम 4 अंक: {{account_last4}}) में आधार सीडिंग एवं NPCI DBT मैपर सक्रिय करने हेतु अनुरोध\n\nमहोदय/महोदया,\n\nमैं {{applicant_name}}, आपकी शाखा का खाताधारक हूँ (खाते के अंतिम 4 अंक: {{account_last4}})। सरकारी योजना की DBT राशि NPCI मैपर सक्रिय न होने के कारण खाते में नहीं आ रही है।\n\nअनुरोध है कि मेरे इस खाते को सरकारी प्रत्यक्ष लाभ अंतरण (DBT) प्राप्त करने हेतु NPCI आधार मैपर पर सक्रिय करने की कृपा करें। हस्ताक्षरित सहमति पत्र व पासबुक प्रति संलग्न है।\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Account Holder Name", "label_hi": "खाताधारक का नाम", "required": True},
                {"key": "bank_name", "label_en": "Bank Name", "label_hi": "बैंक का नाम", "required": True},
                {"key": "branch_name", "label_en": "Branch Name & City", "label_hi": "शाखा का नाम व शहर", "required": True},
                {"key": "account_last4", "label_en": "Last 4 digits ONLY of Bank Account", "label_hi": "बैंक खाते के केवल अंतिम 4 अंक", "required": True},
            ],
            ["Bank Passbook Copy", "Signed NPCI Aadhaar Seeding Consent Form (provided at bank)"],
        ),
        (
            "document-correction-application",
            "correction_request",
            "civic-grievance",
            "Official Document Name / Address / DOB Correction Request",
            "सरकारी दस्तावेज़ में नाम / पता / जन्मतिथि सुधार आवेदन पत्र",
            "To,\nThe Competent Issuing Authority / Tehsildar / Municipal Registrar,\nDistrict: {{district}}, {{state}}\n\nSubject: Application for correction of {{field_to_correct}} in {{document_name}} (Ref No: {{application_id}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, resident of {{address}}, respectfully submit that my {{document_name}} (Reference No: {{application_id}}) incorrectly records {{field_to_correct}} as '{{incorrect_value}}' instead of '{{correct_value}}'.\n\nSupporting verified documents showing the correct entry are enclosed. Kindly carry out the necessary correction and issue an updated record.\n\nYours faithfully,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nसक्षम जारीकर्ता अधिकारी / तहसीलदार / नगर पंजीयक,\nजिला: {{district}}, {{state}}\n\nविषय: {{document_name}} (संदर्भ संख्या: {{application_id}}) में {{field_to_correct}} सुधार हेतु आवेदन\n\nमहोदय/महोदया,\n\nनिवेदन है कि मैं {{applicant_name}}, निवासी {{address}}, के {{document_name}} (संख्या: {{application_id}}) में {{field_to_correct}} गलती से '{{incorrect_value}}' अंकित हो गया है, जबकि सही विवरण '{{correct_value}}' है।\n\nसही विवरण के समर्थन में प्रमाणित दस्तावेज़ संलग्न हैं। कृपया आवश्यक सुधार कर अद्यतन प्रति जारी करने की कृपा करें।\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Applicant Name", "label_hi": "आवेदक का नाम", "required": True},
                {"key": "document_name", "label_en": "Document Name (e.g. Ration Card / Birth Certificate)", "label_hi": "दस्तावेज़ का नाम", "required": True},
                {"key": "application_id", "label_en": "Document / Reference Number", "label_hi": "दस्तावेज़ संख्या", "required": True},
                {"key": "field_to_correct", "label_en": "Field to Correct (Name / DOB / Address)", "label_hi": "सुधार हेतु विवरण (नाम/जन्मतिथि/पता)", "required": True},
                {"key": "incorrect_value", "label_en": "Incorrect Entry Currently Printed", "label_hi": "वर्तमान गलत विवरण", "required": True},
                {"key": "correct_value", "label_en": "Correct Entry Requested", "label_hi": "सही विवरण", "required": True},
                {"key": "state", "label_en": "State", "label_hi": "राज्य", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "address", "label_en": "Full Address", "label_hi": "पूरा पता", "required": True},
            ],
            ["Copy of Existing Document", "Supporting Official Proof (School Marksheet / Gazette / Birth Record)"],
        ),
        (
            "civic-grievance-letter",
            "grievance_letter",
            "civic-grievance",
            "Civic Service Grievance Letter (Water / Sanitation / Roads)",
            "नागरिक सुविधा शिकायत पत्र (जल / स्वच्छता / सड़क)",
            "To,\nThe Municipal Commissioner / District Magistrate,\nDistrict: {{district}}, {{state}}\n\nSubject: Grievance regarding {{civic_issue}} in {{locality}}\n\nRespected Sir/Madam,\n\nI am writing to draw your attention to a persistent civic issue in {{locality}}, District {{district}}: {{civic_issue}}.\n\nDetails: {{additional_details}}\n\nDespite earlier complaints (if any: {{application_id}}), the issue continues to cause severe inconvenience to local residents. We kindly request urgent inspection and resolution by the concerned department.\n\nYours sincerely,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nनगर आयुक्त / जिलाधिकारी,\nजिला: {{district}}, {{state}}\n\nविषय: {{locality}} में {{civic_issue}} की समस्या के निवारण हेतु शिकायत\n\nमहोदय/महोदया,\n\nहम आपका ध्यान {{locality}}, जिला {{district}} में हो रही {{civic_issue}} की गंभीर समस्या की ओर आकर्षित करना चाहते हैं।\n\nविवरण: {{additional_details}}\n\nपूर्व शिकायत संख्या (यदि हो): {{application_id}}। अनुरोध है कि संबंधित विभाग द्वारा शीघ्र निरीक्षण एवं समाधान सुनिश्चित किया जाए।\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Citizen Name", "label_hi": "नागरिक का नाम", "required": True},
                {"key": "locality", "label_en": "Ward / Mohalla / Village", "label_hi": "वार्ड / मोहल्ला / ग्राम", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "state", "label_en": "State", "label_hi": "राज्य", "required": True},
                {"key": "civic_issue", "label_en": "Civic Issue (e.g., Water Supply / Broken Drain)", "label_hi": "नागरिक समस्या", "required": True},
                {"key": "application_id", "label_en": "Prior Complaint Ticket (optional)", "label_hi": "पूर्व शिकायत संख्या (वैकल्पिक)", "required": False, "default": "N/A"},
                {"key": "additional_details", "label_en": "Description & Duration", "label_hi": "समस्या का विवरण व अवधि", "required": True},
            ],
            ["Photos of Civic Issue (optional)", "Prior Complaint Ticket Screenshot (if available)"],
        ),
        (
            "general-rti-or-representation",
            "administrative_representation",
            "legal-aid",
            "Formal Administrative Representation / Status Inquiry Letter",
            "औपचारिक प्रशासनिक आवेदन / स्थिति जानकारी पत्र",
            "To,\nThe Public Grievance Officer / Head of Department,\n{{department_name}}, {{district}}, {{state}}\n\nSubject: Administrative Representation regarding {{subject_matter}} (Ref: {{application_id}})\n\nRespected Sir/Madam,\n\nI, {{applicant_name}}, resident of {{address}}, submit this formal representation concerning {{subject_matter}} (Reference Number: {{application_id}}).\n\n{{additional_details}}\n\nI request your office to examine the matter as per Citizen Charter timelines and inform me of the action taken or current status.\n\nYours faithfully,\n{{applicant_name}}\nDate: {{date}}",
            "सेवा में,\nलोक शिकायत अधिकारी / विभागाध्यक्ष,\n{{department_name}}, {{district}}, {{state}}\n\nविषय: {{subject_matter}} के संबंध में औपचारिक प्रशासनिक निवेदन (संदर्भ: {{application_id}})\n\nमहोदय/महोदया,\n\nमैं {{applicant_name}}, निवासी {{address}}, {{subject_matter}} (संदर्भ संख्या: {{application_id}}) के संबंध में यह औपचारिक निवेदन प्रस्तुत कर रहा/रही हूँ।\n\n{{additional_details}}\n\nअनुरोध है कि नागरिक चार्टर समय सीमा के अनुसार मामले की जांच कर की गई कार्रवाई से अवगत कराने की कृपा करें।\n\nभवदीय,\n{{applicant_name}}\nदिनांक: {{date}}",
            [
                {"key": "applicant_name", "label_en": "Applicant Name", "label_hi": "आवेदक का नाम", "required": True},
                {"key": "department_name", "label_en": "Department Name", "label_hi": "विभाग का नाम", "required": True},
                {"key": "state", "label_en": "State", "label_hi": "राज्य", "required": True},
                {"key": "district", "label_en": "District", "label_hi": "जिला", "required": True},
                {"key": "address", "label_en": "Address", "label_hi": "पता", "required": True},
                {"key": "subject_matter", "label_en": "Subject Matter", "label_hi": "विषय", "required": True},
                {"key": "application_id", "label_en": "Reference / Application No.", "label_hi": "संदर्भ / आवेदन संख्या", "required": True},
                {"key": "additional_details", "label_en": "Detailed Statement", "label_hi": "विस्तृत विवरण", "required": True},
            ],
            ["Copy of Prior Application / Acknowledgement", "Relevant Supporting Documents"],
        ),
    ]

    for slug, ttype, cat_slug, t_en, t_hi, b_en, b_hi, fields, req_docs in templates_data:
        tpl = Template(slug=slug, template_type=ttype, category_id=cat_map[cat_slug].id, is_active=True)
        db.add(tpl)
        db.flush()
        db.add(
            TemplateVersion(
                template_id=tpl.id,
                version_number=1,
                title_en=t_en,
                title_hi=t_hi,
                body_en=b_en,
                body_hi=b_hi,
                fields_schema_json=fields,
                required_docs_json=req_docs,
                status="published",
                last_verified_at=now,
            )
        )

    db.commit()


def sync_verified_flagship_schemes(db: Session) -> int:
    """Idempotently add verified Central & State flagship schemes if missing (safe on existing DBs)."""
    now = datetime.now(timezone.utc)
    default_cat = db.query(Category).filter(Category.slug == "pensions").first() or db.query(Category).first()
    if not default_cat:
        return 0

    cat_by_slug = {c.slug: c for c in db.query(Category).all()}
    state_by_code = {s.code: s for s in db.query(State).all()}

    flagships = [
        {
            "slug": "jharkhand-mukhyamantri-maiya-samman-yojana",
            "category": "pensions",
            "type": "state",
            "state": "JH",
            "dept": "Department of Women, Child Development & Social Security, Govt. of Jharkhand",
            "url": "https://mmmsy.jharkhand.gov.in/",
            "domain": "mmmsy.jharkhand.gov.in",
            "target": "women",
            "featured": True,
            "title_en": "Jharkhand Mukhyamantri Maiya Samman Yojana (MMMSY)",
            "title_hi": "झारखंड मुख्यमंत्री मंईयां सम्मान योजना",
            "summary_en": "Direct monthly financial assistance scheme for eligible women residents of Jharkhand aged 18 to 50 years.",
            "summary_hi": "झारखंड की 18 से 50 वर्ष आयु की पात्र महिला निवासियों के लिए प्रत्यक्ष मासिक वित्तीय सहायता योजना।",
            "benefits_en": "Monthly Direct Benefit Transfer (DBT) financial assistance into Aadhaar-linked bank account.",
            "benefits_hi": "आधार-लिंक्ड बैंक खाते में प्रतिमाह प्रत्यक्ष लाभ अंतरण (DBT) सहायता।",
            "elig_en": "Permanent women resident of Jharkhand aged 18–50 years with Aadhaar-seeded bank account and valid ration/residence proof, not covered by excluded government/tax categories.",
            "elig_hi": "झारखंड की 18–50 वर्ष की स्थायी महिला निवासी जिनका आधार-सीडेड बैंक खाता हो।",
            "proc_en": "Apply online via mmmsy.jharkhand.gov.in or at local Pragya Kendra / Panchayat / Ward camp with Aadhaar, bank passbook, and ration card.",
            "proc_hi": "आधार, बैंक पासबुक और राशन कार्ड के साथ mmmsy.jharkhand.gov.in या नजदीकी प्रज्ञा केंद्र / पंचायत शिविर में आवेदन करें।",
        },
        {
            "slug": "mp-mukhyamantri-ladli-behna-yojana",
            "category": "pensions",
            "type": "state",
            "state": "MP",
            "dept": "Women & Child Development Department, Govt. of Madhya Pradesh",
            "url": "https://cmladlibahna.mp.gov.in/",
            "domain": "cmladlibahna.mp.gov.in",
            "target": "women",
            "featured": True,
            "title_en": "Madhya Pradesh Mukhyamantri Ladli Behna Yojana",
            "title_hi": "मध्य प्रदेश मुख्यमंत्री लाड़ली बहना योजना",
            "summary_en": "Monthly economic independence and nutrition support for eligible women residents of Madhya Pradesh.",
            "summary_hi": "मध्य प्रदेश की पात्र महिला निवासियों के आर्थिक स्वावलंबन और पोषण के लिए मासिक सहायता योजना।",
            "benefits_en": "Monthly DBT assistance credited directly to the beneficiary's Aadhaar-enabled bank account.",
            "benefits_hi": "लाभार्थी के आधार-सक्षम बैंक खाते में प्रतिमाह DBT सहायता।",
            "elig_en": "Married/widowed/divorced/abandoned women residents of Madhya Pradesh within notified age and family income limits.",
            "elig_hi": "निर्धारित आयु एवं पारिवारिक आय सीमा के अंतर्गत मध्य प्रदेश की पात्र महिला निवासी।",
            "proc_en": "Check Samagra ID & Aadhaar e-KYC status on cmladlibahna.mp.gov.in and apply through authorized Gram Panchayat / Ward camps.",
            "proc_hi": "cmladlibahna.mp.gov.in पर समग्र आईडी व आधार e-KYC स्थिति जांचें और ग्राम पंचायत/वार्ड शिविर से आवेदन करें।",
        },
        {
            "slug": "up-mukhyamantri-kanya-sumangala-yojana",
            "category": "education",
            "type": "state",
            "state": "UP",
            "dept": "Department of Women & Child Development, Govt. of Uttar Pradesh",
            "url": "https://mksy.up.gov.in/women_welfare/",
            "domain": "mksy.up.gov.in",
            "target": "students",
            "featured": False,
            "title_en": "UP Mukhyamantri Kanya Sumangala Yojana",
            "title_hi": "उ.प्र. मुख्यमंत्री कन्या सुमंगला योजना",
            "summary_en": "Six-stage conditional cash transfer supporting girl child birth, immunization, and education in Uttar Pradesh.",
            "summary_hi": "उत्तर प्रदेश में बालिकाओं के जन्म, टीकाकरण और शिक्षा को प्रोत्साहित करने हेतु छह चरणों में वित्तीय सहायता।",
            "benefits_en": "Staged financial grants from birth through Class 12 / graduation admission as per UP guidelines.",
            "benefits_hi": "जन्म से लेकर कक्षा 12 / स्नातक प्रवेश तक चरणबद्ध वित्तीय अनुदान।",
            "elig_en": "Permanent resident families of Uttar Pradesh with annual income up to the notified limit and up to two girl children.",
            "elig_hi": "निर्धारित वार्षिक आय सीमा के अंतर्गत उत्तर प्रदेश के स्थायी निवासी परिवार।",
            "proc_en": "Register and upload birth/school/bank proofs online on mksy.up.gov.in.",
            "proc_hi": "mksy.up.gov.in पर ऑनलाइन पंजीकरण करें और जन्म/विद्यालय/बैंक प्रमाण अपलोड करें।",
        },
        {
            "slug": "bihar-student-credit-card-yojana",
            "category": "education",
            "type": "state",
            "state": "BR",
            "dept": "Education Department & Planning Dept, Govt. of Bihar",
            "url": "https://www.7nishchay-yuvaupmission.bihar.gov.in/",
            "domain": "www.7nishchay-yuvaupmission.bihar.gov.in",
            "target": "students",
            "featured": False,
            "title_en": "Bihar Student Credit Card Yojana (BSCCY)",
            "title_hi": "बिहार स्टूडेंट क्रेडिट कार्ड योजना",
            "summary_en": "Concessional education loan support up to Rs. 4 lakh for 12th-pass students of Bihar pursuing higher/technical education.",
            "summary_hi": "उच्च/तकनीकी शिक्षा प्राप्त करने वाले बिहार के 12वीं उत्तीर्ण विद्यार्थियों के लिए ₹4 लाख तक का रियायती शिक्षा ऋण।",
            "benefits_en": "Education loan up to Rs. 4,00,000 at subsidized interest rates for tuition, hostel, and books.",
            "benefits_hi": "ट्यूशन, हॉस्टल और पुस्तकों के लिए ₹4,00,000 तक का रियायती शिक्षा ऋण।",
            "elig_en": "Permanent resident of Bihar who has passed Class 12 and secured admission in an approved higher/technical institution.",
            "elig_hi": "बिहार के स्थायी निवासी जिन्होंने 12वीं कक्षा उत्तीर्ण की हो और मान्यता प्राप्त संस्थान में प्रवेश लिया हो।",
            "proc_en": "Register on 7nishchay-yuvaupmission.bihar.gov.in and complete document verification at DRCC.",
            "proc_hi": "7nishchay-yuvaupmission.bihar.gov.in पर पंजीकरण करें और DRCC पर दस्तावेज़ सत्यापन कराएं।",
        },
        {
            "slug": "odisha-subhadra-yojana",
            "category": "pensions",
            "type": "state",
            "state": "OD",
            "dept": "Women & Child Development Department, Govt. of Odisha",
            "url": "https://subhadra.odisha.gov.in/",
            "domain": "subhadra.odisha.gov.in",
            "target": "women",
            "featured": True,
            "title_en": "Odisha Subhadra Yojana",
            "title_hi": "ओडिशा सुभद्रा योजना",
            "summary_en": "Financial assistance scheme providing Rs. 10,000 per year in two installments to eligible women aged 21–60 in Odisha.",
            "summary_hi": "ओडिशा की 21–60 वर्ष की पात्र महिलाओं को दो किस्तों में ₹10,000 प्रति वर्ष की वित्तीय सहायता।",
            "benefits_en": "Rs. 10,000 annually (two Rs. 5,000 DBT installments) for 5 years plus digital incentive.",
            "benefits_hi": "5 वर्षों तक प्रति वर्ष ₹10,000 (₹5,000 की दो DBT किस्तें) एवं डिजिटल प्रोत्साहन।",
            "elig_en": "Women residents of Odisha aged 21–60 years covered under NFSA/SFSA or within family income threshold, with Aadhaar-seeded DBT bank account.",
            "elig_hi": "ओडिशा की 21–60 वर्ष की पात्र महिला निवासी जिनका आधार-सीडेड बैंक खाता हो।",
            "proc_en": "Submit application with Aadhaar e-KYC via subhadra.odisha.gov.in, Mo Seba Kendra, or Anganwadi center.",
            "proc_hi": "subhadra.odisha.gov.in या मो सेवा केंद्र / आंगनवाड़ी केंद्र के माध्यम से आधार e-KYC सहित आवेदन करें।",
        },
        {
            "slug": "karnataka-gruha-lakshmi-scheme",
            "category": "pensions",
            "type": "state",
            "state": "KA",
            "dept": "Department of Women & Child Development, Govt. of Karnataka",
            "url": "https://sevasindhugs.karnataka.gov.in/",
            "domain": "sevasindhugs.karnataka.gov.in",
            "target": "women",
            "featured": False,
            "title_en": "Karnataka Gruha Lakshmi Guarantee Scheme",
            "title_hi": "कर्नाटक गृह लक्ष्मी योजना",
            "summary_en": "Monthly Rs. 2,000 financial assistance to the woman head of household in Karnataka.",
            "summary_hi": "कर्नाटक में परिवार की महिला मुखिया को प्रतिमाह ₹2,000 की वित्तीय सहायता।",
            "benefits_en": "Rs. 2,000 per month transferred directly to the woman head's bank account.",
            "benefits_hi": "परिवार की महिला मुखिया के बैंक खाते में प्रतिमाह ₹2,000 DBT।",
            "elig_en": "Woman head of family listed on BPL/APL/Antyodaya ration card in Karnataka (non-taxpayer).",
            "elig_hi": "कर्नाटक के राशन कार्ड में दर्ज परिवार की महिला मुखिया (गैर-आयकरदाता)।",
            "proc_en": "Apply through Seva Sindhu Guarantee portal (sevasindhugs.karnataka.gov.in) or KarnatakaOne / GramaOne center.",
            "proc_hi": "सेवा सिंधु गारंटी पोर्टल (sevasindhugs.karnataka.gov.in) या ग्रामवन/कर्नाटकवन केंद्र से आवेदन करें।",
        },
        {
            "slug": "pm-surya-ghar-muft-bijli-yojana",
            "category": "housing",
            "type": "central",
            "state": None,
            "dept": "Ministry of New and Renewable Energy (MNRE), Govt. of India",
            "url": "https://pmsuryaghar.gov.in/",
            "domain": "pmsuryaghar.gov.in",
            "target": "all_citizens",
            "featured": True,
            "title_en": "PM Surya Ghar: Muft Bijli Yojana",
            "title_hi": "पीएम सूर्य घर: मुफ्त बिजली योजना",
            "summary_en": "Central rooftop solar subsidy scheme offering up to Rs. 78,000 subsidy and up to 300 units of free electricity per month for residential households.",
            "summary_hi": "आवासीय घरों के लिए छत पर सोलर पैनल लगाने पर ₹78,000 तक की सब्सिडी और 300 यूनिट तक मुफ्त बिजली योजना।",
            "benefits_en": "Subsidy of Rs. 30,000 (1 kW), Rs. 60,000 (2 kW), and up to Rs. 78,000 (3 kW+) credited via DBT.",
            "benefits_hi": "1 kW पर ₹30,000, 2 kW पर ₹60,000 और 3 kW+ पर ₹78,000 तक की सब्सिडी।",
            "elig_en": "Indian residential electricity consumers with a valid domestic electricity connection and suitable roof space.",
            "elig_hi": "वैध घरेलू बिजली कनेक्शन और उपयुक्त छत वाले भारतीय आवासीय उपभोक्ता।",
            "proc_en": "Register on pmsuryaghar.gov.in with consumer number, select DISCOM & empaneled vendor, install rooftop solar, and receive DBT subsidy.",
            "proc_hi": "pmsuryaghar.gov.in पर उपभोक्ता संख्या से पंजीकरण करें, DISCOM व विक्रेता चुनें और इंस्टॉलेशन के बाद सब्सिडी प्राप्त करें।",
        },
    ]

    added = 0
    for item in flagships:
        existing_sc = db.query(Scheme).filter(Scheme.slug == item["slug"]).first()
        if existing_sc:
            if item["state"] and item["state"] in state_by_code:
                target_st = state_by_code[item["state"]]
                for sc_scope in db.query(SchemeScope).filter(SchemeScope.scheme_id == existing_sc.id).all():
                    if sc_scope.state_id is None and sc_scope.is_national:
                        sc_scope.is_national = False
                        sc_scope.state_id = target_st.id
                        sc_scope.coverage_notes = f"State-specific verified scheme for {target_st.name_en}."
                        added += 1
            continue
        source = db.query(OfficialSource).filter(OfficialSource.base_url == item["url"]).first()
        if not source:
            source = OfficialSource(
                publisher_name=item["dept"][:200],
                domain=item["domain"][:150],
                base_url=item["url"][:500],
                source_type="state_dept" if item["type"] == "state" else "central_ministry",
                last_checked_at=now,
            )
            db.add(source)
            db.flush()

        cat = cat_by_slug.get(item["category"], default_cat)
        sc = Scheme(
            slug=item["slug"],
            category_id=cat.id,
            scheme_type=item["type"],
            responsible_department=item["dept"],
            official_application_url=item["url"],
            official_source_id=source.id,
            information_status="verified",
            target_group=item["target"],
            is_featured=item["featured"],
            last_verified_at=now,
        )
        db.add(sc)
        db.flush()
        db.add(
            SchemeVersion(
                scheme_id=sc.id,
                version_number=1,
                title_en=item["title_en"],
                title_hi=item["title_hi"],
                summary_en=item["summary_en"],
                summary_hi=item["summary_hi"],
                benefits_en=item["benefits_en"],
                benefits_hi=item["benefits_hi"],
                eligibility_summary_en=item["elig_en"],
                eligibility_summary_hi=item["elig_hi"],
                application_process_en=item["proc_en"],
                application_process_hi=item["proc_hi"],
                status="published",
                published_at=now,
            )
        )
        st = state_by_code.get(item["state"]) if item["state"] else None
        db.add(
            SchemeScope(
                scheme_id=sc.id,
                is_national=(st is None),
                state_id=st.id if st else None,
                coverage_notes=(
                    f"State-specific verified scheme for {st.name_en}."
                    if st
                    else "Verified National Central Scheme applicable across all 28 States and 8 UTs."
                ),
            )
        )
        added += 1

    if added:
        db.commit()
    seed_verified_government_news(db)
    return added


def seed_verified_government_news(db: Session) -> int:
    """Idempotently seed Level-1 verified official portal reference notices."""
    import hashlib
    from app.models.models import GovernmentNews

    now = datetime.now(timezone.utc)
    baseline = [
        {
            "headline": "PM-KISAN e-KYC & Aadhaar Bank Seeding Verification Guidance",
            "summary": "Farmers receiving PM-KISAN installments must ensure e-KYC and NPCI Aadhaar bank-account seeding are completed on pmkisan.gov.in.",
            "details": "Official portal guidance states that installments are credited via Direct Benefit Transfer (DBT) only to Aadhaar-seeded bank accounts with completed e-KYC.",
            "category": "agriculture",
            "department": "Ministry of Agriculture & Farmers Welfare",
            "source_name": "PM-KISAN Official Portal",
            "source_url": "https://pmkisan.gov.in/",
            "related_scheme_slug": "pm-kisan-samman-nidhi",
        },
        {
            "headline": "National Scholarship Portal (NSP) One-Time Registration (OTR) Portal",
            "summary": "Students applying for Central and State scholarships on scholarships.gov.in use One-Time Registration (OTR) for application tracking.",
            "details": "Applicants should verify institute-level and district-level verification status directly on the official National Scholarship Portal.",
            "category": "education",
            "department": "Ministry of Electronics & Information Technology / NSP",
            "source_name": "National Scholarship Portal",
            "source_url": "https://scholarships.gov.in/",
            "related_scheme_slug": "national-scholarship-portal-nsp",
        },
        {
            "headline": "NSAP Old Age, Widow & Disability Pension Life-Certificate Verification",
            "summary": "NSAP social-security pension beneficiaries can verify payment and sanction details through nsap.nic.in and state social welfare portals.",
            "details": "Annual verification and bank account accuracy help avoid payment holds at treasury/PFMS level.",
            "category": "pension",
            "department": "Ministry of Rural Development",
            "source_name": "NSAP Official Portal",
            "source_url": "https://nsap.nic.in/",
            "related_scheme_slug": "nsap-old-age-pension-ignoaps",
        },
        {
            "headline": "CPGRAMS Central Public Grievance Redress & Monitoring Portal",
            "summary": "Citizens facing unresolved Central or State public-service delays can submit formal grievances on pgportal.gov.in.",
            "details": "CPGRAMS provides official tracking numbers and escalation channels across ministries and participating states.",
            "category": "welfare",
            "department": "Department of Administrative Reforms & Public Grievances",
            "source_name": "CPGRAMS Official Portal",
            "source_url": "https://pgportal.gov.in/",
            "related_scheme_slug": None,
        },
    ]

    added = 0
    for item in baseline:
        c_hash = hashlib.sha256(f"{item['source_url']}|{item['headline']}".encode("utf-8")).hexdigest()
        if db.query(GovernmentNews).filter(GovernmentNews.content_hash == c_hash).first():
            continue
        db.add(
            GovernmentNews(
                headline=item["headline"],
                summary=item["summary"],
                details=item["details"],
                category=item["category"],
                jurisdiction_scope="national",
                state_code=None,
                department=item["department"],
                published_date=now,
                effective_date=now,
                source_name=item["source_name"],
                source_url=item["source_url"],
                content_hash=c_hash,
                verification_status="level_1_verified",
                related_scheme_slug=item["related_scheme_slug"],
            )
        )
        added += 1
    if added:
        db.commit()
    return added
