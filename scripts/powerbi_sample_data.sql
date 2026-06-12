-- =============================================================
-- STATIONIA — Power BI Sample Data
-- 50 chatbot sessions + 30 campaign results
-- Compatible PostgreSQL 14+ (Odoo 17)
--
-- Run AFTER scripts/powerbi_views.sql :
--   psql -U odoo -d stationa -f scripts/powerbi_sample_data.sql
-- =============================================================

-- =============================================================
-- SECTION 0 — Extend tables with columns needed for Power BI
-- (idempotent: ADD COLUMN IF NOT EXISTS)
-- =============================================================

ALTER TABLE stationa_chatbot_sessions
    ADD COLUMN IF NOT EXISTS user_message  TEXT,
    ADD COLUMN IF NOT EXISTS session_date  DATE,
    ADD COLUMN IF NOT EXISTS city          VARCHAR(100);

ALTER TABLE stationa_campaign_results
    ADD COLUMN IF NOT EXISTS campaign_id   VARCHAR(20),
    ADD COLUMN IF NOT EXISTS send_date     DATE,
    ADD COLUMN IF NOT EXISTS total_sent    INTEGER  DEFAULT 0,
    ADD COLUMN IF NOT EXISTS opened        INTEGER  DEFAULT 0,
    ADD COLUMN IF NOT EXISTS clicked       INTEGER  DEFAULT 0,
    ADD COLUMN IF NOT EXISTS converted     INTEGER  DEFAULT 0,
    ADD COLUMN IF NOT EXISTS channel       VARCHAR(20) DEFAULT 'whatsapp',
    ADD COLUMN IF NOT EXISTS open_rate     NUMERIC(6,4) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS click_rate    NUMERIC(6,4) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS conv_rate     NUMERIC(6,4) DEFAULT 0;


-- =============================================================
-- SECTION 1 — 50 chatbot sessions
-- Distribution: fr 52 % | ar 31 % | darija 17 %
-- Cities weighted: Casablanca > Rabat > Marrakech > …
-- =============================================================

INSERT INTO stationa_chatbot_sessions
    (session_id, language, message_count, programme_detected, lead_captured,
     created_at, last_activity, user_message, session_date, city)
VALUES

-- ── Français (rows 1–26, 52 %) ──────────────────────────────────────────────
(gen_random_uuid(),'fr', 7,'Lalla_Home',    false, NOW()-'3 days'::interval,  NOW()-'3 days'::interval,
 'Comment puis-je m''inscrire au programme Lalla Home?',
 CURRENT_DATE-3,  'Casablanca'),

(gen_random_uuid(),'fr', 5,'Dare',          false, NOW()-'8 days'::interval,  NOW()-'8 days'::interval,
 'Quelles sont les conditions d''éligibilité pour Dare?',
 CURRENT_DATE-8,  'Rabat'),

(gen_random_uuid(),'fr', 9,'Robotika',      false, NOW()-'15 days'::interval, NOW()-'15 days'::interval,
 'Quelle est la durée du programme Robotika?',
 CURRENT_DATE-15, 'Casablanca'),

(gen_random_uuid(),'fr', 4,'CFYE',          false, NOW()-'22 days'::interval, NOW()-'22 days'::interval,
 'Puis-je bénéficier du programme CFYE si je suis étudiant?',
 CURRENT_DATE-22, 'Marrakech'),

(gen_random_uuid(),'fr', 6,'Green_Impulse', false, NOW()-'31 days'::interval, NOW()-'31 days'::interval,
 'Comment postuler au programme Green Impulse?',
 CURRENT_DATE-31, 'Casablanca'),

(gen_random_uuid(),'fr',11,'Agri_Innov',    true,  NOW()-'38 days'::interval, NOW()-'38 days'::interval,
 'Je cherche un financement pour mon projet agricole',
 CURRENT_DATE-38, 'Fès'),

(gen_random_uuid(),'fr', 8,'Smart_Energie', false, NOW()-'44 days'::interval, NOW()-'44 days'::interval,
 'Quel programme pour une startup d''énergie renouvelable?',
 CURRENT_DATE-44, 'Rabat'),

(gen_random_uuid(),'fr', 3,'CliMark',       false, NOW()-'51 days'::interval, NOW()-'51 days'::interval,
 'Comment fonctionne le financement carbone de CliMark?',
 CURRENT_DATE-51, 'Casablanca'),

(gen_random_uuid(),'fr', 7,'INDH_Khemisset',false, NOW()-'57 days'::interval, NOW()-'57 days'::interval,
 'Quelles villes sont couvertes par INDH Khémisset?',
 CURRENT_DATE-57, 'Meknès'),

(gen_random_uuid(),'fr', 5,'Eco_Artisan',   true,  NOW()-'63 days'::interval, NOW()-'63 days'::interval,
 'Est-ce qu''Eco Artisan accepte les femmes artisanes?',
 CURRENT_DATE-63, 'Fès'),

(gen_random_uuid(),'fr',10,'Lalla_Home_2',  false, NOW()-'69 days'::interval, NOW()-'69 days'::interval,
 'Lalla Home 2 est-il ouvert aux femmes sans diplôme?',
 CURRENT_DATE-69, 'Casablanca'),

(gen_random_uuid(),'fr', 6,'Lalla_Home',    false, NOW()-'72 days'::interval, NOW()-'72 days'::interval,
 'Je suis femme entrepreneur, que propose Lalla Home?',
 CURRENT_DATE-72, 'Rabat'),

(gen_random_uuid(),'fr', 4,'Dare',          false, NOW()-'5 days'::interval,  NOW()-'5 days'::interval,
 'Comment développer mon entreprise avec Dare?',
 CURRENT_DATE-5,  'Casablanca'),

(gen_random_uuid(),'fr', 8,'Robotika',      false, NOW()-'12 days'::interval, NOW()-'12 days'::interval,
 'Y a-t-il une formation en robotique pour les jeunes?',
 CURRENT_DATE-12, 'Agadir'),

(gen_random_uuid(),'fr', 5,'CFYE',          false, NOW()-'19 days'::interval, NOW()-'19 days'::interval,
 'Quels sont les critères de sélection de CFYE?',
 CURRENT_DATE-19, 'Tanger'),

(gen_random_uuid(),'fr', 7,'Green_Impulse', true,  NOW()-'26 days'::interval, NOW()-'26 days'::interval,
 'Mon projet vert peut-il bénéficier de Green Impulse?',
 CURRENT_DATE-26, 'Rabat'),

(gen_random_uuid(),'fr', 3,'Agri_Innov',    false, NOW()-'33 days'::interval, NOW()-'33 days'::interval,
 'Agri Innov s''adresse-t-il aux coopératives agricoles?',
 CURRENT_DATE-33, 'Marrakech'),

(gen_random_uuid(),'fr', 9,'Smart_Energie', false, NOW()-'40 days'::interval, NOW()-'40 days'::interval,
 'Station A soutient-elle les projets solaires?',
 CURRENT_DATE-40, 'Casablanca'),

(gen_random_uuid(),'fr', 6,'CliMark',       false, NOW()-'47 days'::interval, NOW()-'47 days'::interval,
 'Quel accompagnement propose CliMark pour les PME?',
 CURRENT_DATE-47, 'Rabat'),

(gen_random_uuid(),'fr', 4,'INDH_Khemisset',true,  NOW()-'54 days'::interval, NOW()-'54 days'::interval,
 'J''ai 28 ans et je vis à Khémisset, suis-je éligible?',
 CURRENT_DATE-54, 'Marrakech'),

(gen_random_uuid(),'fr', 7,'Eco_Artisan',   false, NOW()-'61 days'::interval, NOW()-'61 days'::interval,
 'Comment valoriser mon artisanat avec Eco Artisan?',
 CURRENT_DATE-61, 'Casablanca'),

(gen_random_uuid(),'fr', 5,'Lalla_Home_2',  false, NOW()-'68 days'::interval, NOW()-'68 days'::interval,
 'Puis-je rejoindre la 2ème cohorte Lalla Home?',
 CURRENT_DATE-68, 'Fès'),

(gen_random_uuid(),'fr', 8,'Dare',          false, NOW()-'75 days'::interval, NOW()-'75 days'::interval,
 'Bonjour, je veux en savoir plus sur le programme Dare',
 CURRENT_DATE-75, 'Casablanca'),

(gen_random_uuid(),'fr', 6,'Lalla_Home',    true,  NOW()-'11 days'::interval, NOW()-'11 days'::interval,
 'Station A propose-t-il un accompagnement pour les femmes?',
 CURRENT_DATE-11, 'Rabat'),

(gen_random_uuid(),'fr', 4,'Robotika',      false, NOW()-'18 days'::interval, NOW()-'18 days'::interval,
 'Quel programme pour un ingénieur passionné par la robotique?',
 CURRENT_DATE-18, 'Casablanca'),

(gen_random_uuid(),'fr', 9,'CFYE',          false, NOW()-'25 days'::interval, NOW()-'25 days'::interval,
 'Comment soumettre un projet à CFYE?',
 CURRENT_DATE-25, 'Agadir'),

-- ── Arabe / العربية (rows 27–42, 31 %) ──────────────────────────────────────
(gen_random_uuid(),'ar', 7,'Lalla_Home',    false, NOW()-'32 days'::interval, NOW()-'32 days'::interval,
 'كيف يمكنني التسجيل في برنامج لالة الهوم؟',
 CURRENT_DATE-32, 'Casablanca'),

(gen_random_uuid(),'ar', 5,'Dare',          false, NOW()-'39 days'::interval, NOW()-'39 days'::interval,
 'ما هي شروط الاستفادة من برنامج Dare؟',
 CURRENT_DATE-39, 'Rabat'),

(gen_random_uuid(),'ar', 9,'Robotika',      true,  NOW()-'46 days'::interval, NOW()-'46 days'::interval,
 'كم تبلغ مدة برنامج Robotika وما مخرجاته؟',
 CURRENT_DATE-46, 'Marrakech'),

(gen_random_uuid(),'ar', 4,'CFYE',          false, NOW()-'53 days'::interval, NOW()-'53 days'::interval,
 'هل يمكنني الانضمام إلى CFYE من مدينة فاس؟',
 CURRENT_DATE-53, 'Fès'),

(gen_random_uuid(),'ar', 6,'Green_Impulse', false, NOW()-'60 days'::interval, NOW()-'60 days'::interval,
 'أريد تقديم مشروعي البيئي لبرنامج Green Impulse',
 CURRENT_DATE-60, 'Casablanca'),

(gen_random_uuid(),'ar', 8,'Agri_Innov',    false, NOW()-'67 days'::interval, NOW()-'67 days'::interval,
 'ما الدعم الذي يقدمه Agri Innov للتعاونيات الفلاحية؟',
 CURRENT_DATE-67, 'Marrakech'),

(gen_random_uuid(),'ar', 5,'Smart_Energie', false, NOW()-'74 days'::interval, NOW()-'74 days'::interval,
 'هل تدعم Station A مشاريع الطاقة الشمسية؟',
 CURRENT_DATE-74, 'Rabat'),

(gen_random_uuid(),'ar', 3,'INDH_Khemisset',false, NOW()-'81 days'::interval, NOW()-'81 days'::interval,
 'ما هي شروط الانضمام لبرنامج INDH خنيفرة؟',
 CURRENT_DATE-81, 'Casablanca'),

(gen_random_uuid(),'ar', 7,'Lalla_Home_2',  false, NOW()-'6 days'::interval,  NOW()-'6 days'::interval,
 'هل برنامج لالة الهوم 2 مفتوح للنساء من كل المدن؟',
 CURRENT_DATE-6,  'Casablanca'),

(gen_random_uuid(),'ar', 9,'Eco_Artisan',   true,  NOW()-'13 days'::interval, NOW()-'13 days'::interval,
 'أريد تسجيل مشروعي الحرفي في برنامج Eco Artisan',
 CURRENT_DATE-13, 'Fès'),

(gen_random_uuid(),'ar', 6,'CliMark',       false, NOW()-'20 days'::interval, NOW()-'20 days'::interval,
 'كيف يعمل برنامج CliMark في مجال الكربون؟',
 CURRENT_DATE-20, 'Rabat'),

(gen_random_uuid(),'ar', 4,'Lalla_Home',    false, NOW()-'27 days'::interval, NOW()-'27 days'::interval,
 'ما هي المزايا التي تقدمها Station A للنساء الرياديات؟',
 CURRENT_DATE-27, 'Casablanca'),

(gen_random_uuid(),'ar', 8,'Dare',          false, NOW()-'34 days'::interval, NOW()-'34 days'::interval,
 'كيف أتقدم بمشروعي لبرنامج Dare؟',
 CURRENT_DATE-34, 'Tanger'),

(gen_random_uuid(),'ar', 5,'Robotika',      false, NOW()-'41 days'::interval, NOW()-'41 days'::interval,
 'هل برنامج Robotika متاح في أكادير؟',
 CURRENT_DATE-41, 'Agadir'),

(gen_random_uuid(),'ar', 7,'CFYE',          true,  NOW()-'48 days'::interval, NOW()-'48 days'::interval,
 'ما هي الوثائق المطلوبة للتقدم إلى CFYE؟',
 CURRENT_DATE-48, 'Marrakech'),

(gen_random_uuid(),'ar', 3,'Agri_Innov',    false, NOW()-'55 days'::interval, NOW()-'55 days'::interval,
 'هل يمكن لمؤسسة غير ربحية الاستفادة من Agri Innov؟',
 CURRENT_DATE-55, 'Casablanca'),

-- ── Darija / الدارجة (rows 43–50, 17 %) ─────────────────────────────────────
(gen_random_uuid(),'darija', 8,'Lalla_Home',    false, NOW()-'62 days'::interval, NOW()-'62 days'::interval,
 'Kifash nsjel f programme Lalla Home?',
 CURRENT_DATE-62, 'Casablanca'),

(gen_random_uuid(),'darija', 5,'Dare',          false, NOW()-'69 days'::interval, NOW()-'69 days'::interval,
 'Chno huma shart dial programme Dare?',
 CURRENT_DATE-69, 'Rabat'),

(gen_random_uuid(),'darija', 9,'Robotika',      false, NOW()-'76 days'::interval, NOW()-'76 days'::interval,
 'Chhal t9ed l programme Robotika?',
 CURRENT_DATE-76, 'Casablanca'),

(gen_random_uuid(),'darija', 4,'CFYE',          true,  NOW()-'83 days'::interval, NOW()-'83 days'::interval,
 'Wash ana eligible l programme CFYE?',
 CURRENT_DATE-83, 'Marrakech'),

(gen_random_uuid(),'darija', 6,'INDH_Khemisset',false, NOW()-'10 days'::interval, NOW()-'10 days'::interval,
 'Wash Station A kayna f Khémisset?',
 CURRENT_DATE-10, 'Marrakech'),

(gen_random_uuid(),'darija', 7,'Agri_Innov',    false, NOW()-'17 days'::interval, NOW()-'17 days'::interval,
 'Bgit n3raf chno kayn dial msa3da l fallahin?',
 CURRENT_DATE-17, 'Fès'),

(gen_random_uuid(),'darija', 3,'Smart_Energie', false, NOW()-'24 days'::interval, NOW()-'24 days'::interval,
 'Fin nkhdm m3a conseil dial station a l energie?',
 CURRENT_DATE-24, 'Rabat'),

(gen_random_uuid(),'darija',10,'Lalla_Home_2',  false, NOW()-'31 days'::interval, NOW()-'31 days'::interval,
 'Wash Lalla Home 2 mzyan l nssa machi diplomées?',
 CURRENT_DATE-31, 'Casablanca');


-- =============================================================
-- SECTION 2 — 30 campaign results
-- Programmes cycled across all 11; channels 60 % WA / 40 % email
-- =============================================================

INSERT INTO stationa_campaign_results
    (campaign_name, programme, canal, sent_at,
     campaign_id, send_date, total_sent, opened, clicked, converted,
     channel, open_rate, click_rate, conv_rate)
VALUES

('Lancement Lalla Home — Cohorte 1',      'Lalla_Home',     'email',    NOW()-'168 days'::interval,
 'CAMP001', CURRENT_DATE-168, 350, 161, 27,  3,  'email',    0.4600, 0.1677, 0.1111),

('Campagne CFYE Printemps 2024',           'CFYE',           'whatsapp', NOW()-'155 days'::interval,
 'CAMP002', CURRENT_DATE-155, 280, 140, 31,  4,  'whatsapp', 0.5000, 0.2214, 0.1290),

('Robotika — Appel à candidatures',        'Robotika',       'whatsapp', NOW()-'141 days'::interval,
 'CAMP003', CURRENT_DATE-141, 420, 189, 38,  4,  'whatsapp', 0.4500, 0.2011, 0.1053),

('Green Impulse — Formulaire d''intérêt',  'Green_Impulse',  'email',    NOW()-'126 days'::interval,
 'CAMP004', CURRENT_DATE-126, 195,  68, 10,  1,  'email',    0.3487, 0.1471, 0.1000),

('INDH Khémisset — Ouverture inscriptions','INDH_Khemisset', 'whatsapp', NOW()-'112 days'::interval,
 'CAMP005', CURRENT_DATE-112, 500, 275, 50,  4,  'whatsapp', 0.5500, 0.1818, 0.0800),

('Dare — Femmes entrepreneures 2024',      'Dare',           'whatsapp', NOW()-'98 days'::interval,
 'CAMP006', CURRENT_DATE-98,  320, 170, 36,  4,  'whatsapp', 0.5313, 0.2118, 0.1111),

('Agri Innov — Coopératives agricoles',    'Agri_Innov',     'email',    NOW()-'84 days'::interval,
 'CAMP007', CURRENT_DATE-84,  240,  98, 13,  1,  'email',    0.4083, 0.1327, 0.0769),

('Smart Energie — Startups cleantech',     'Smart_Energie',  'whatsapp', NOW()-'70 days'::interval,
 'CAMP008', CURRENT_DATE-70,  180,  86, 16,  1,  'whatsapp', 0.4778, 0.1860, 0.0625),

('CliMark — Financement carbone',          'CliMark',        'email',    NOW()-'56 days'::interval,
 'CAMP009', CURRENT_DATE-56,  150,  56,  8,  1,  'email',    0.3733, 0.1429, 0.1250),

('Eco Artisan — Artisans durables',        'Eco_Artisan',    'whatsapp', NOW()-'42 days'::interval,
 'CAMP010', CURRENT_DATE-42,  210, 109, 17,  2,  'whatsapp', 0.5190, 0.1560, 0.1176),

('Lalla Home 2 — Deuxième cohorte',        'Lalla_Home_2',   'whatsapp', NOW()-'28 days'::interval,
 'CAMP011', CURRENT_DATE-28,  380, 217, 50,  5,  'whatsapp', 0.5711, 0.2304, 0.1000),

('Ramadan 2024 — Tous programmes',         'Lalla_Home',     'whatsapp', NOW()-'165 days'::interval,
 'CAMP012', CURRENT_DATE-165, 450, 270, 68,  7,  'whatsapp', 0.6000, 0.2519, 0.1029),

('Newsletter Été 2024 — Station A',        'Dare',           'email',    NOW()-'148 days'::interval,
 'CAMP013', CURRENT_DATE-148, 300, 120, 14,  2,  'email',    0.4000, 0.1167, 0.1429),

('Relance leads inactifs T3-2024',         'Robotika',       'email',    NOW()-'133 days'::interval,
 'CAMP014', CURRENT_DATE-133, 160,  48,  5,  1,  'email',    0.3000, 0.1042, 0.2000),

('Webinaire Entrepreneuriat Féminin',      'Lalla_Home',     'email',    NOW()-'119 days'::interval,
 'CAMP015', CURRENT_DATE-119, 250, 108, 19,  2,  'email',    0.4320, 0.1759, 0.1053),

('Forum Station A Casablanca 2024',        'CFYE',           'whatsapp', NOW()-'105 days'::interval,
 'CAMP016', CURRENT_DATE-105, 400, 200, 40,  4,  'whatsapp', 0.5000, 0.2000, 0.1000),

('Campagne SMS Rentrée Septembre',         'INDH_Khemisset', 'whatsapp', NOW()-'91 days'::interval,
 'CAMP017', CURRENT_DATE-91,  350, 168, 32,  3,  'whatsapp', 0.4800, 0.1905, 0.0938),

('Email Bienvenue Nouveaux inscrits',      'Green_Impulse',  'email',    NOW()-'77 days'::interval,
 'CAMP018', CURRENT_DATE-77,  120,  72,  9,  1,  'email',    0.6000, 0.1250, 0.1111),

('Relance abandons formulaire CFYE',       'CFYE',           'email',    NOW()-'63 days'::interval,
 'CAMP019', CURRENT_DATE-63,  180,  76, 16,  1,  'email',    0.4222, 0.2105, 0.0625),

('Push notification app ESTIA',            'Dare',           'whatsapp', NOW()-'49 days'::interval,
 'CAMP020', CURRENT_DATE-49,  500, 290, 70,  6,  'whatsapp', 0.5800, 0.2414, 0.0857),

('Campagne B2B Green Impulse Q4',          'Green_Impulse',  'email',    NOW()-'35 days'::interval,
 'CAMP021', CURRENT_DATE-35,  140,  46,  5,  1,  'email',    0.3286, 0.1087, 0.2000),

('Sensibilisation Agri Innov Meknès',      'Agri_Innov',     'whatsapp', NOW()-'21 days'::interval,
 'CAMP022', CURRENT_DATE-21,  200,  90, 14,  1,  'whatsapp', 0.4500, 0.1556, 0.0714),

('Campagne Fin d''Année 2024',             'Smart_Energie',  'whatsapp', NOW()-'175 days'::interval,
 'CAMP023', CURRENT_DATE-175, 350, 165, 30,  3,  'whatsapp', 0.4714, 0.1818, 0.1000),

('Bonne Année 2025 — Station A',           'CliMark',        'whatsapp', NOW()-'157 days'::interval,
 'CAMP024', CURRENT_DATE-157, 420, 181, 25,  3,  'whatsapp', 0.4310, 0.1381, 0.1200),

('Lancement Eco Artisan T1-2025',          'Eco_Artisan',    'email',    NOW()-'142 days'::interval,
 'CAMP025', CURRENT_DATE-142, 280, 109, 12,  1,  'email',    0.3893, 0.1101, 0.0833),

('Robotika — Cohorte 3 ouverte',           'Robotika',       'whatsapp', NOW()-'128 days'::interval,
 'CAMP026', CURRENT_DATE-128, 390, 199, 44,  5,  'whatsapp', 0.5103, 0.2211, 0.1136),

('CFYE — Dernier appel S1-2025',           'CFYE',           'email',    NOW()-'114 days'::interval,
 'CAMP027', CURRENT_DATE-114, 320, 147, 25,  3,  'email',    0.4594, 0.1701, 0.1200),

('Smart Energie — Partenaires B2B Q2',     'Smart_Energie',  'email',    NOW()-'99 days'::interval,
 'CAMP028', CURRENT_DATE-99,  175,  67,  8,  1,  'email',    0.3829, 0.1194, 0.1250),

('Dare — Campagne virale S1-2025',         'Dare',           'whatsapp', NOW()-'85 days'::interval,
 'CAMP029', CURRENT_DATE-85,  480, 269, 62,  6,  'whatsapp', 0.5604, 0.2305, 0.0968),

('Forum Innovation Rabat 2025',            'Lalla_Home_2',   'whatsapp', NOW()-'70 days'::interval,
 'CAMP030', CURRENT_DATE-70,  310, 155, 31,  4,  'whatsapp', 0.5000, 0.2000, 0.1290);
