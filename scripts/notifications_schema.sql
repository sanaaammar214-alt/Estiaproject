-- =============================================================================
-- ESTIA — Journalisation des notifications
-- =============================================================================
-- Table de trace de tous les envois (WhatsApp / Email) effectués par le module
-- backend/notifications. Optionnelle : si elle n'existe pas (ou si la base n'est
-- pas configurée via NOTIFY_DB_URL / DATABASE_URL), le code dégrade gracieusement
-- et n'écrit rien — aucun envoi n'échoue pour autant.
--
-- Application :
--   psql "$NOTIFY_DB_URL" -f scripts/notifications_schema.sql
--   -- ou, sur la base Odoo :
--   psql -h localhost -U odoo -d stationa -f scripts/notifications_schema.sql
-- =============================================================================

CREATE TABLE IF NOT EXISTS stationa_notifications (
    id          SERIAL PRIMARY KEY,
    lead_id     UUID,                       -- id du lead (NULL si non rattaché)
    channel     VARCHAR(20),                -- whatsapp | email
    provider    VARCHAR(20),                -- meta | twilio | smtp | resend | odoo | demo | disabled
    status      VARCHAR(20),                -- sent | skipped | failed | disabled
    detail      TEXT,                       -- message diagnostique (motif, erreur…)
    external_id VARCHAR(100),               -- id Meta/Twilio/Resend/Odoo si disponible
    created_at  TIMESTAMP DEFAULT NOW()
);

-- Index utiles pour le reporting du dashboard (filtres par lead / canal / date).
CREATE INDEX IF NOT EXISTS idx_stationa_notifications_lead    ON stationa_notifications (lead_id);
CREATE INDEX IF NOT EXISTS idx_stationa_notifications_channel ON stationa_notifications (channel);
CREATE INDEX IF NOT EXISTS idx_stationa_notifications_created ON stationa_notifications (created_at);
