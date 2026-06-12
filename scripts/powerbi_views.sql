-- =============================================================
-- STATIONIA — Power BI Read-Only Views
-- PostgreSQL 14+ / Odoo 17 CRM
--
-- Run as the Odoo superuser (e.g. odoo or postgres):
--   psql -U odoo -d stationa -f scripts/powerbi_views.sql
--
-- Tables touched : read-only on all existing Odoo tables.
-- Two tracking tables are created (IF NOT EXISTS) so the
-- chatbot-session and campaign views always resolve.
-- =============================================================

-- =============================================================
-- SECTION 0 — Tracking tables (ESTIA-specific, not Odoo core)
-- =============================================================

-- Chatbot session log (populated by FastAPI /chat endpoint if
-- session persistence is added; view returns empty until then).
CREATE TABLE IF NOT EXISTS stationa_chatbot_sessions (
    id            BIGSERIAL PRIMARY KEY,
    session_id    UUID        NOT NULL,
    language      VARCHAR(10) NOT NULL DEFAULT 'fr',  -- fr | ar | darija
    message_count INTEGER     NOT NULL DEFAULT 1,
    programme_detected VARCHAR(100),
    lead_captured BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Campaign send log (populated by FastAPI /dashboard/marketing/send).
CREATE TABLE IF NOT EXISTS stationa_campaign_results (
    id               BIGSERIAL PRIMARY KEY,
    campaign_name    VARCHAR(200) NOT NULL,
    canal            VARCHAR(50)  NOT NULL DEFAULT 'whatsapp',  -- whatsapp | email
    programme        VARCHAR(100),
    sent_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    total_recipients INTEGER      NOT NULL DEFAULT 0,
    sent_count       INTEGER      NOT NULL DEFAULT 0,
    failed_count     INTEGER      NOT NULL DEFAULT 0,
    skipped_count    INTEGER      NOT NULL DEFAULT 0
);


-- =============================================================
-- SECTION 1 — v_leads_summary
-- One row per lead issued from the ESTIA Chatbot source.
-- Programme and pôle are resolved from crm.tag (many2many).
-- =============================================================
CREATE OR REPLACE VIEW v_leads_summary AS
SELECT
    cl.id                                               AS lead_id,
    cl.name                                             AS lead_name,

    -- Programme token (Fikra, CFYE, Lalla_Home …)
    (
        SELECT ct.name
        FROM   crm_tag ct
        JOIN   crm_lead_tag_rel ltr ON ct.id = ltr.tag_id
        WHERE  ltr.lead_id = cl.id
          AND  ct.name IN (
                   'Fikra','CFYE','Tamwil','Wajed','INDH','INDH_Khemisset',
                   'Fundpreneur_INDH','Lalla_Home','CraftPreneur',
                   'BoostJob','Robotika','Digipreneur'
               )
        LIMIT 1
    )                                                   AS programme,

    -- Pôle analytique (B2G / B2B/B2C / Twiza)
    (
        SELECT ct.name
        FROM   crm_tag ct
        JOIN   crm_lead_tag_rel ltr ON ct.id = ltr.tag_id
        WHERE  ltr.lead_id = cl.id
          AND  ct.name IN ('B2G','B2B/B2C','Twiza')
        LIMIT 1
    )                                                   AS pole,

    us.name                                             AS source,
    cs.name                                             AS stage,
    cs.sequence                                         AS stage_order,
    cl.city,
    cl.create_date,
    COALESCE(cl.probability, 0)::numeric(5,2)          AS probability,
    rp.name                                             AS partner_name,
    COALESCE(rp.phone,  cl.phone)                      AS partner_phone,
    COALESCE(rp.email,  cl.email_from)                 AS partner_email
FROM       crm_lead     cl
LEFT JOIN  crm_stage    cs ON cs.id = cl.stage_id
LEFT JOIN  utm_source   us ON us.id = cl.source_id
LEFT JOIN  res_partner  rp ON rp.id = cl.partner_id
WHERE      us.name  = 'ESTIA Chatbot'
  AND      cl.active = TRUE;


-- =============================================================
-- SECTION 2 — v_crm_pipeline
-- Lead count + average probability per CRM stage.
-- =============================================================
CREATE OR REPLACE VIEW v_crm_pipeline AS
SELECT
    cs.name                                             AS stage_name,
    cs.sequence                                         AS stage_order,
    COUNT(cl.id)                                        AS lead_count,
    ROUND(AVG(COALESCE(cl.probability, 0))::numeric, 2) AS avg_probability
FROM       crm_stage cs
LEFT JOIN  crm_lead  cl
        ON cl.stage_id  = cs.id
       AND cl.active    = TRUE
       AND cl.source_id IN (SELECT id FROM utm_source WHERE name = 'ESTIA Chatbot')
GROUP BY   cs.id, cs.name, cs.sequence
ORDER BY   cs.sequence;


-- =============================================================
-- SECTION 3 — v_leads_by_programme
-- Total leads + conversion rate per programme + pôle.
-- =============================================================
CREATE OR REPLACE VIEW v_leads_by_programme AS
WITH base AS (
    SELECT
        cl.id AS lead_id,
        cs.name AS stage,
        (
            SELECT ct.name
            FROM   crm_tag ct
            JOIN   crm_lead_tag_rel ltr ON ct.id = ltr.tag_id
            WHERE  ltr.lead_id = cl.id
              AND  ct.name IN (
                       'Fikra','CFYE','Tamwil','Wajed','INDH','INDH_Khemisset',
                       'Fundpreneur_INDH','Lalla_Home','CraftPreneur',
                       'BoostJob','Robotika','Digipreneur'
                   )
            LIMIT 1
        ) AS programme,
        (
            SELECT ct.name
            FROM   crm_tag ct
            JOIN   crm_lead_tag_rel ltr ON ct.id = ltr.tag_id
            WHERE  ltr.lead_id = cl.id
              AND  ct.name IN ('B2G','B2B/B2C','Twiza')
            LIMIT 1
        ) AS pole
    FROM       crm_lead  cl
    LEFT JOIN  crm_stage cs ON cs.id = cl.stage_id
    WHERE      cl.source_id IN (SELECT id FROM utm_source WHERE name = 'ESTIA Chatbot')
      AND      cl.active = TRUE
)
SELECT
    COALESCE(programme, 'Non attribué')                 AS programme,
    COALESCE(pole,      'Non attribué')                 AS pole,
    COUNT(*)                                            AS total_leads,
    COUNT(*) FILTER (WHERE stage = 'Converti')          AS leads_convertis,
    ROUND(
        COUNT(*) FILTER (WHERE stage = 'Converti')::numeric
        / NULLIF(COUNT(*), 0) * 100,
        2
    )                                                   AS taux_conversion_pct
FROM   base
GROUP  BY programme, pole
ORDER  BY total_leads DESC;


-- =============================================================
-- SECTION 4 — v_leads_by_source
-- Conversion rate broken down by UTM source.
-- Includes all leads (not just ESTIA) to compare channels.
-- =============================================================
CREATE OR REPLACE VIEW v_leads_by_source AS
SELECT
    COALESCE(us.name, 'Directe / Inconnue')            AS utm_source,
    COUNT(cl.id)                                        AS total_leads,
    COUNT(cl.id) FILTER (WHERE cs.name = 'Converti')   AS leads_convertis,
    ROUND(
        COUNT(cl.id) FILTER (WHERE cs.name = 'Converti')::numeric
        / NULLIF(COUNT(cl.id), 0) * 100,
        2
    )                                                   AS taux_conversion_pct
FROM       crm_lead   cl
LEFT JOIN  utm_source us ON us.id = cl.source_id
LEFT JOIN  crm_stage  cs ON cs.id = cl.stage_id
WHERE      cl.active = TRUE
GROUP BY   us.name
ORDER BY   total_leads DESC;


-- =============================================================
-- SECTION 5 — v_leads_timeline
-- Leads grouped by week, month, and year for time-series charts.
-- =============================================================
CREATE OR REPLACE VIEW v_leads_timeline AS
SELECT
    DATE_TRUNC('week',  cl.create_date)::date           AS week_start,
    DATE_TRUNC('month', cl.create_date)::date           AS month_start,
    EXTRACT(YEAR  FROM  cl.create_date)::integer        AS year,
    EXTRACT(MONTH FROM  cl.create_date)::integer        AS month_num,
    TO_CHAR(cl.create_date, 'YYYY-"W"IW')              AS year_week,
    TO_CHAR(cl.create_date, 'YYYY-MM')                 AS year_month,
    COUNT(cl.id)                                        AS lead_count,
    COUNT(cl.id) FILTER (WHERE cs.name = 'Converti')   AS leads_convertis
FROM       crm_lead  cl
LEFT JOIN  crm_stage cs ON cs.id = cl.stage_id
WHERE      cl.source_id IN (SELECT id FROM utm_source WHERE name = 'ESTIA Chatbot')
  AND      cl.active     = TRUE
  AND      cl.create_date IS NOT NULL
GROUP BY
    DATE_TRUNC('week',  cl.create_date),
    DATE_TRUNC('month', cl.create_date),
    EXTRACT(YEAR  FROM  cl.create_date),
    EXTRACT(MONTH FROM  cl.create_date),
    TO_CHAR(cl.create_date, 'YYYY-"W"IW'),
    TO_CHAR(cl.create_date, 'YYYY-MM')
ORDER BY   week_start;


-- =============================================================
-- SECTION 6 — v_chatbot_sessions
-- Aggregated from stationa_chatbot_sessions tracking table.
-- Returns empty rows until FastAPI session logging is wired up.
-- =============================================================
CREATE OR REPLACE VIEW v_chatbot_sessions AS
SELECT
    DATE_TRUNC('day', created_at)::date                 AS session_date,
    language,
    COUNT(DISTINCT session_id)                          AS session_count,
    SUM(message_count)                                  AS total_messages,
    ROUND(AVG(message_count)::numeric, 2)               AS avg_messages_per_session,
    COUNT(DISTINCT session_id) FILTER (WHERE lead_captured = TRUE)
                                                        AS sessions_with_lead
FROM   stationa_chatbot_sessions
GROUP  BY DATE_TRUNC('day', created_at), language
ORDER  BY session_date DESC, language;


-- =============================================================
-- SECTION 7 — v_campaign_results
-- Aggregated from stationa_campaign_results tracking table.
-- Returns empty rows until FastAPI campaign logging is wired up.
-- =============================================================
CREATE OR REPLACE VIEW v_campaign_results AS
SELECT
    campaign_name,
    canal,
    programme,
    sent_at::date                                       AS campaign_date,
    total_recipients,
    sent_count,
    failed_count,
    skipped_count,
    ROUND(
        sent_count::numeric / NULLIF(total_recipients, 0) * 100,
        2
    )                                                   AS taux_envoi_pct
FROM   stationa_campaign_results
ORDER  BY sent_at DESC;


-- =============================================================
-- SECTION 8 — Read-only Power BI user
-- Replace 'ChangeMe!PowerBI2024' with a strong password.
-- Replace 'stationa' with your actual Odoo database name
-- (check ODOO_DB in your .env file).
-- =============================================================
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM pg_catalog.pg_roles WHERE rolname = 'powerbi_reader'
    ) THEN
        CREATE ROLE powerbi_reader
            WITH LOGIN
            PASSWORD 'ChangeMe!PowerBI2024'
            CONNECTION LIMIT 5;
        RAISE NOTICE 'Role powerbi_reader created.';
    ELSE
        RAISE NOTICE 'Role powerbi_reader already exists — skipping creation.';
    END IF;
END
$$;

-- Grant connect on the Odoo database (replace 'stationa' if needed)
GRANT CONNECT ON DATABASE stationa TO powerbi_reader;
GRANT USAGE  ON SCHEMA public       TO powerbi_reader;

GRANT SELECT ON v_leads_summary      TO powerbi_reader;
GRANT SELECT ON v_crm_pipeline       TO powerbi_reader;
GRANT SELECT ON v_leads_by_programme TO powerbi_reader;
GRANT SELECT ON v_leads_by_source    TO powerbi_reader;
GRANT SELECT ON v_leads_timeline     TO powerbi_reader;
GRANT SELECT ON v_chatbot_sessions   TO powerbi_reader;
GRANT SELECT ON v_campaign_results   TO powerbi_reader;

-- Also grant read on the backing tracking tables
GRANT SELECT ON stationa_chatbot_sessions  TO powerbi_reader;
GRANT SELECT ON stationa_campaign_results  TO powerbi_reader;
