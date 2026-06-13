"""Réinitialise les leads de démonstration dans Odoo CRM (Station A).

But : supprimer les leads de TEST pollués (doublons, emails bidons, champs vides)
puis injecter 60 leads mockés réalistes, prêts pour une soutenance / démo dashboard.

Réutilise la couche Odoo existante (``OdooClient`` + le pattern de ``sync_lead``)
et le référentiel métier de ``backend/odoo/crm.py`` (programmes, pôles, étapes, source).

Idempotent sur les tags / sources / stages (find_or_create), PAS sur les leads :
chaque exécution recrée les 60 leads (d'où la suppression préalable par défaut).

Lancement :
    python scripts/seed_odoo_leads.py            # suppression confirmée à la main
    python scripts/seed_odoo_leads.py --yes      # sans confirmation
    python scripts/seed_odoo_leads.py --keep      # ajoute sans rien supprimer
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from typing import Any, Dict, List, Optional

# Permet l'exécution directe (python scripts/seed_odoo_leads.py) en ajoutant la racine projet.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.odoo.client import OdooClient, OdooError  # noqa: E402
from backend.odoo.crm import (  # noqa: E402
    POLE_BY_PROGRAMME,
    SOURCE_NAME,
    _programme_label,
)

# --- Jeu de 60 leads mockés réalistes ----------------------------------------
# NB : le MOCK_LEADS du frontend (dashboardMocks.js) ne contenait que 2 exemples.
# Ces 60 leads sont générés ici, alignés sur le référentiel de crm.py :
#   - programme_token ∈ clés de POLE_BY_PROGRAMME
#   - pole = POLE_BY_PROGRAMME[programme_token]
#   - statut : valeur initiale dans les littéraux, mais RÉASSIGNÉE en entonnoir
#     selon la date (voir STAGE_DISTRIBUTION / _assign_stages_by_date ci-dessous).
# Chaque dict suit la structure du frontend :
#   { nom, telephone, email, programme (libellé), programme_token, pole, ville, date, statut }

# Pôles abrégés pour limiter la répétition à la saisie.
_B2G = "B2G"
_B2C = "B2B/B2C"
_TWZ = "Twiza"

# Étapes (reprises de CRM_STAGES, gardées en local pour lisibilité des données).
_NOUVEAU = "Nouveau lead"
_QUALIFIE = "Qualifié par ESTIA"
_ENCOURS = "En cours de traitement"
_INSCRIT = "Inscrit au programme"
_CONVERTI = "Converti"


def _lead(nom, tel, email, token, ville, date, statut) -> Dict[str, Any]:
    """Construit un dict lead, le pôle étant déduit du programme via le référentiel."""
    return {
        "nom": nom,
        "telephone": tel,
        "email": email,
        "programme": _programme_label(token),  # libellé lisible (underscores -> espaces)
        "programme_token": token,
        "pole": POLE_BY_PROGRAMME.get(token),
        "ville": ville,
        "date": date,
        "statut": statut,
    }


MOCK_LEADS: List[Dict[str, Any]] = [
    _lead("Amina Ouazzani", "0612345601", "amina.ouazzani@gmail.com", "Fikra", "Casablanca", "2026-01-14", _CONVERTI),
    _lead("Youssef El Amrani", "0612345602", "youssef.elamrani@gmail.com", "CFYE", "Rabat", "2026-01-21", _INSCRIT),
    _lead("Salma Benjelloun", "0612345603", "salma.benjelloun@gmail.com", "Tamwil", "Marrakech", "2026-02-03", _QUALIFIE),
    _lead("Mehdi Tazi", "0612345604", "mehdi.tazi@gmail.com", "Wajed", "Fès", "2026-02-09", _ENCOURS),
    _lead("Khadija Alaoui", "0612345605", "khadija.alaoui@gmail.com", "INDH", "Tanger", "2026-02-15", _NOUVEAU),
    _lead("Omar Berrada", "0612345606", "omar.berrada@gmail.com", "INDH_Khemisset", "Khémisset", "2026-02-18", _QUALIFIE),
    _lead("Nisrine Chraibi", "0612345607", "nisrine.chraibi@gmail.com", "Fundpreneur_INDH", "Meknès", "2026-02-22", _CONVERTI),
    _lead("Hamza Lahlou", "0612345608", "hamza.lahlou@gmail.com", "Lalla_Home", "Salé", "2026-02-27", _INSCRIT),
    _lead("Imane Sebti", "0612345609", "imane.sebti@gmail.com", "CraftPreneur", "Essaouira", "2026-03-02", _ENCOURS),
    _lead("Anas Bennani", "0612345610", "anas.bennani@gmail.com", "BoostJob", "Casablanca", "2026-03-05", _NOUVEAU),
    _lead("Yasmine Kabbaj", "0612345611", "yasmine.kabbaj@gmail.com", "Robotika", "Rabat", "2026-03-08", _QUALIFIE),
    _lead("Reda Filali", "0612345612", "reda.filali@gmail.com", "Digipreneur", "Agadir", "2026-03-11", _CONVERTI),
    _lead("Sara Idrissi", "0612345613", "sara.idrissi@gmail.com", "Fikra", "Oujda", "2026-03-14", _INSCRIT),
    _lead("Bilal Naciri", "0612345614", "bilal.naciri@gmail.com", "CFYE", "Kénitra", "2026-03-17", _ENCOURS),
    _lead("Ghita Mernissi", "0612345615", "ghita.mernissi@gmail.com", "Tamwil", "Tétouan", "2026-03-19", _NOUVEAU),
    _lead("Zakaria Ouahbi", "0612345616", "zakaria.ouahbi@gmail.com", "Wajed", "Mohammedia", "2026-03-21", _QUALIFIE),
    _lead("Hajar Belmekki", "0612345617", "hajar.belmekki@gmail.com", "INDH", "Casablanca", "2026-03-23", _CONVERTI),
    _lead("Othmane Saidi", "0612345618", "othmane.saidi@gmail.com", "INDH_Khemisset", "Khémisset", "2026-03-25", _INSCRIT),
    _lead("Loubna Rachidi", "0612345619", "loubna.rachidi@gmail.com", "Fundpreneur_INDH", "Beni Mellal", "2026-03-27", _ENCOURS),
    _lead("Ayoub El Khattabi", "0612345620", "ayoub.khattabi@gmail.com", "Lalla_Home", "Nador", "2026-03-29", _NOUVEAU),
    _lead("Meryem Bouzid", "0612345621", "meryem.bouzid@gmail.com", "CraftPreneur", "Chefchaouen", "2026-04-01", _QUALIFIE),
    _lead("Ismail Daoudi", "0612345622", "ismail.daoudi@gmail.com", "BoostJob", "Rabat", "2026-04-03", _CONVERTI),
    _lead("Nada Skalli", "0612345623", "nada.skalli@gmail.com", "Robotika", "Casablanca", "2026-04-05", _INSCRIT),
    _lead("Soufiane Ghali", "0612345624", "soufiane.ghali@gmail.com", "Digipreneur", "Marrakech", "2026-04-07", _ENCOURS),
    _lead("Rania Bensouda", "0612345625", "rania.bensouda@gmail.com", "Fikra", "Fès", "2026-04-09", _NOUVEAU),
    _lead("Karim Lamrani", "0612345626", "karim.lamrani@gmail.com", "CFYE", "Tanger", "2026-04-11", _QUALIFIE),
    _lead("Doha Cherkaoui", "0612345627", "doha.cherkaoui@gmail.com", "Tamwil", "Agadir", "2026-04-13", _CONVERTI),
    _lead("Walid Benslimane", "0612345628", "walid.benslimane@gmail.com", "Wajed", "Salé", "2026-04-15", _INSCRIT),
    _lead("Hiba Zniber", "0612345629", "hiba.zniber@gmail.com", "INDH", "Meknès", "2026-04-17", _ENCOURS),
    _lead("Tarik Bouchama", "0612345630", "tarik.bouchama@gmail.com", "INDH_Khemisset", "Khémisset", "2026-04-19", _NOUVEAU),
    _lead("Wiam El Idrissi", "0612345631", "wiam.elidrissi@gmail.com", "Fundpreneur_INDH", "Settat", "2026-04-21", _QUALIFIE),
    _lead("Fouad Mansouri", "0612345632", "fouad.mansouri@gmail.com", "Lalla_Home", "El Jadida", "2026-04-23", _CONVERTI),
    _lead("Asmae Tahiri", "0612345633", "asmae.tahiri@gmail.com", "CraftPreneur", "Essaouira", "2026-04-25", _INSCRIT),
    _lead("Marouane Sefrioui", "0612345634", "marouane.sefrioui@gmail.com", "BoostJob", "Casablanca", "2026-04-27", _ENCOURS),
    _lead("Lina Bargach", "0612345635", "lina.bargach@gmail.com", "Robotika", "Rabat", "2026-04-29", _NOUVEAU),
    _lead("Adam Fettah", "0612345636", "adam.fettah@gmail.com", "Digipreneur", "Tanger", "2026-05-01", _QUALIFIE),
    _lead("Chaimae Boutaleb", "0612345637", "chaimae.boutaleb@gmail.com", "Fikra", "Casablanca", "2026-05-03", _CONVERTI),
    _lead("Nabil Harrak", "0612345638", "nabil.harrak@gmail.com", "CFYE", "Kénitra", "2026-05-05", _INSCRIT),
    _lead("Oumaima Slaoui", "0612345639", "oumaima.slaoui@gmail.com", "Tamwil", "Marrakech", "2026-05-07", _ENCOURS),
    _lead("Ilyas Benhima", "0612345640", "ilyas.benhima@gmail.com", "Wajed", "Fès", "2026-05-09", _NOUVEAU),
    _lead("Sanae Drissi", "0612345641", "sanae.drissi@gmail.com", "INDH", "Tétouan", "2026-05-11", _QUALIFIE),
    _lead("Hicham Ait Lahcen", "0612345642", "hicham.aitlahcen@gmail.com", "INDH_Khemisset", "Khémisset", "2026-05-13", _CONVERTI),
    _lead("Kenza Belghiti", "0612345643", "kenza.belghiti@gmail.com", "Fundpreneur_INDH", "Beni Mellal", "2026-05-14", _INSCRIT),
    _lead("Mohammed Sqalli", "0612345644", "mohammed.sqalli@gmail.com", "Lalla_Home", "Oujda", "2026-05-15", _ENCOURS),
    _lead("Salima Ouladi", "0612345645", "salima.ouladi@gmail.com", "CraftPreneur", "Chefchaouen", "2026-05-16", _NOUVEAU),
    _lead("Achraf Kettani", "0612345646", "achraf.kettani@gmail.com", "BoostJob", "Rabat", "2026-05-18", _QUALIFIE),
    _lead("Dina El Gharbi", "0612345647", "dina.elgharbi@gmail.com", "Robotika", "Casablanca", "2026-05-19", _CONVERTI),
    _lead("Yassine Berrada", "0612345648", "yassine.berrada@gmail.com", "Digipreneur", "Agadir", "2026-05-20", _INSCRIT),
    _lead("Maha Lazrak", "0612345649", "maha.lazrak@gmail.com", "Fikra", "Mohammedia", "2026-05-22", _ENCOURS),
    _lead("Rachid Ben Ali", "0612345650", "rachid.benali@gmail.com", "CFYE", "Salé", "2026-05-23", _NOUVEAU),
    _lead("Houda Tounsi", "0612345651", "houda.tounsi@gmail.com", "Tamwil", "Meknès", "2026-05-25", _QUALIFIE),
    _lead("Anouar Fikri", "0612345652", "anouar.fikri@gmail.com", "Wajed", "Tanger", "2026-05-26", _CONVERTI),
    _lead("Siham Maliki", "0612345653", "siham.maliki@gmail.com", "INDH", "Casablanca", "2026-05-27", _INSCRIT),
    _lead("Jad Benkirane", "0612345654", "jad.benkirane@gmail.com", "INDH_Khemisset", "Khémisset", "2026-05-29", _ENCOURS),
    _lead("Nora Hassani", "0612345655", "nora.hassani@gmail.com", "Fundpreneur_INDH", "Settat", "2026-05-30", _NOUVEAU),
    _lead("Taha Moujahid", "0612345656", "taha.moujahid@gmail.com", "Lalla_Home", "El Jadida", "2026-06-01", _QUALIFIE),
    _lead("Lamia Squalli", "0612345657", "lamia.squalli@gmail.com", "CraftPreneur", "Essaouira", "2026-06-03", _CONVERTI),
    _lead("Ziad Amrani", "0612345658", "ziad.amrani@gmail.com", "BoostJob", "Casablanca", "2026-06-05", _INSCRIT),
    _lead("Basma El Kadiri", "0612345659", "basma.elkadiri@gmail.com", "Robotika", "Rabat", "2026-06-08", _ENCOURS),
    _lead("Mounir Zerouali", "0612345660", "mounir.zerouali@gmail.com", "Digipreneur", "Nador", "2026-06-10", _NOUVEAU),
]


# --- Répartition des étapes en ENTONNOIR ------------------------------------
# Quantités exactes sur 60 leads (du plus avancé au plus en amont du tunnel).
# Ordonnée ici du PLUS ANCIEN (avancé) au PLUS RÉCENT (Nouveau lead) : les leads
# anciens ont eu le temps de progresser, les récents viennent d'arriver.
STAGE_DISTRIBUTION = [
    (_CONVERTI, 2),    # les 2 plus anciens
    (_INSCRIT, 5),
    (_ENCOURS, 9),
    (_QUALIFIE, 14),
    (_NOUVEAU, 30),    # les 30 plus récents
]


def _assign_stages_by_date(leads: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Réassigne le ``statut`` de chaque lead en gradient chronologique.

    Trie les leads par date croissante (le plus ancien d'abord) puis applique
    ``STAGE_DISTRIBUTION`` : les plus anciens sont les plus avancés dans le
    tunnel (Converti / Inscrit), les plus récents restent « Nouveau lead ».

    Mute ``leads`` en place (sans réordonner la liste) et le retourne.
    """
    # Séquence d'étapes développée, du rang chronologique 0 (plus ancien) au dernier.
    sequence: List[str] = []
    for stage_name, qty in STAGE_DISTRIBUTION:
        sequence.extend([stage_name] * qty)

    # Garde-fou : la somme des quantités doit couvrir exactement les leads.
    if len(sequence) != len(leads):
        raise ValueError(
            f"STAGE_DISTRIBUTION couvre {len(sequence)} leads, "
            f"mais MOCK_LEADS en contient {len(leads)}."
        )

    # Rangs des leads triés par date croissante (les dates ISO se trient lexicalement).
    ordre_chronologique = sorted(range(len(leads)), key=lambda i: leads[i]["date"])
    for rang, index in enumerate(ordre_chronologique):
        leads[index]["statut"] = sequence[rang]
    return leads


# Applique l'entonnoir dès le chargement du module : MOCK_LEADS porte désormais
# les statuts réalistes (et plus la répartition égale des littéraux ci-dessus).
_assign_stages_by_date(MOCK_LEADS)


# --- Helpers Odoo (réutilisent le pattern de crm.py) -------------------------


def _find_or_create(client: OdooClient, model: str, domain: List[Any], values: Dict[str, Any]) -> int:
    """Retourne l'id d'un enregistrement correspondant au domaine, sinon le crée.

    Identique à ``crm._find_or_create`` — recopié ici pour ne pas dépendre d'un
    helper privé d'un autre module.
    """
    ids = client.call(model, "search", [domain], {"limit": 1})
    if ids:
        return int(ids[0])
    return int(client.call(model, "create", [values]))


def _delete_all_leads(client: OdooClient, assume_yes: bool) -> int:
    """Supprime tous les crm.lead (leads ET opportunités) après confirmation.

    Retourne le nombre supprimé. ``unlink`` du res.partner n'est pas touché :
    on ne supprime que les enregistrements CRM.
    """
    # Domaine vide => tous les crm.lead, quel que soit ``type`` (lead/opportunity).
    lead_ids = client.call("crm.lead", "search", [[]])
    count = len(lead_ids)
    if count == 0:
        print("  • Aucun lead existant à supprimer.")
        return 0

    if not assume_yes:
        reponse = input(f"  ⚠️  Confirmer suppression de {count} leads ? [o/N] ").strip().lower()
        if reponse not in ("o", "oui", "y", "yes"):
            print("  ✗ Suppression annulée par l'utilisateur.")
            sys.exit(1)

    client.call("crm.lead", "unlink", [lead_ids])
    print(f"  ✓ {count} lead(s) supprimé(s).")
    return count


def _create_lead(client: OdooClient, lead: Dict[str, Any]) -> Optional[int]:
    """Crée le res.partner puis le crm.lead pour un lead mocké (cf. sync_lead).

    Retourne l'id du crm.lead créé, ou None si l'étape est introuvable.
    """
    nom = lead["nom"]
    phone = (lead.get("telephone") or "").strip() or False
    email = (lead.get("email") or "").strip() or False
    city = (lead.get("ville") or "").strip() or False
    token = lead.get("programme_token")
    pole = lead.get("pole")
    statut = lead.get("statut")

    # 1) Source UTM "ESTIA Chatbot" (idempotent).
    source_id = _find_or_create(
        client, "utm.source", [["name", "=", SOURCE_NAME]], {"name": SOURCE_NAME}
    )

    # 2) Tags : un tag par programme (token) + un tag par pôle (idempotents).
    tag_ids: List[int] = []
    for tag_name in (token, pole):
        if tag_name:
            tag_ids.append(
                _find_or_create(client, "crm.tag", [["name", "=", tag_name]], {"name": tag_name})
            )

    # 3) Contact res.partner — création systématique (données mockées propres).
    partner_id = int(client.call(
        "res.partner", "create",
        [{"name": nom, "phone": phone, "email": email, "city": city}],
    ))

    # 4) Étape CRM correspondant au statut du lead (par nom).
    stage_ids = client.call("crm.stage", "search", [[["name", "=", statut]]], {"limit": 1})
    if not stage_ids:
        print(f"  ✗ Étape « {statut} » introuvable dans Odoo (lancez setup_odoo.py) — lead « {nom} » ignoré.")
        return None
    stage_id = int(stage_ids[0])

    # 5) Création du crm.lead (mêmes champs que sync_lead, sans champ non standard).
    values: Dict[str, Any] = {
        "name": f"Lead ESTIA — {lead['programme']} — {nom}",
        "contact_name": nom,
        "partner_id": partner_id,
        "phone": phone,
        "email_from": email,
        "city": city,
        "type": "lead",
        "stage_id": stage_id,
        "source_id": source_id,
    }
    if tag_ids:
        values["tag_ids"] = [(6, 0, tag_ids)]

    return int(client.call("crm.lead", "create", [values]))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Réinitialise les leads de démonstration Odoo (suppression + 60 leads mockés)."
    )
    parser.add_argument("--yes", action="store_true", help="Ne pas demander de confirmation pour la suppression.")
    parser.add_argument("--keep", action="store_true", help="Ne rien supprimer : ajouter les leads aux existants.")
    args = parser.parse_args()

    # 1) Connexion Odoo (même pattern que setup_odoo.py).
    client = OdooClient()
    print(f"→ Connexion à Odoo : {client.url} (db={client.db}, user={client.username})")
    try:
        client.authenticate()
        print("✓ Connexion Odoo OK")
    except OdooError as exc:
        print(f"✗ Connexion Odoo échouée : {exc}")
        return 1

    # 2) Suppression des leads existants (sauf --keep).
    print("\n[1/2] Suppression des leads existants")
    if args.keep:
        print("  • --keep : suppression ignorée, ajout aux leads existants.")
    else:
        try:
            _delete_all_leads(client, assume_yes=args.yes)
        except OdooError as exc:
            print(f"  ✗ Suppression échouée : {exc}")
            return 1

    # 3) Injection des 60 leads mockés.
    print(f"\n[2/2] Injection de {len(MOCK_LEADS)} leads mockés")
    par_etape: Counter = Counter()
    par_pole: Counter = Counter()
    crees = 0
    total = len(MOCK_LEADS)
    for index, lead in enumerate(MOCK_LEADS, start=1):
        try:
            lead_id = _create_lead(client, lead)
        except OdooError as exc:
            print(f"  ✗ {index}/{total} — « {lead['nom']} » échoué : {exc}")
            continue
        if lead_id is None:
            continue
        crees += 1
        par_etape[lead["statut"]] += 1
        par_pole[lead["pole"]] += 1
        print(f"  ✓ {index}/{total} — {lead['nom']}")

    # 4) Récapitulatif final.
    print("\n──────────── RÉCAP ────────────")
    print(f"Leads créés : {crees}/{total}")
    print("\nPar étape :")
    for stage, n in par_etape.most_common():
        print(f"  • {stage} : {n}")
    print("\nPar pôle :")
    for pole, n in par_pole.most_common():
        print(f"  • {pole} : {n}")
    print("\n✓ Seed terminé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
