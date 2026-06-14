"""Tests unitaires du moteur de recommandation déterministe (``infer_programme``).

Ces tests verrouillent le comportement des règles métier de ``rag/recommendation.py``
qui associent un profil d'entrepreneur à UN programme parmi les quatorze de
Station A. Ils couvrent en particulier :

- les six scénarios de démonstration présentés dans le rapport (tableau 4.5) ;
- au moins un cas par programme recommandable ;
- les cas de PRIORITÉ entre règles (ex. Khémisset l'emporte sur Twiza,
  CraftPreneur l'emporte sur Digipreneur) ;
- des phrases réalistes en darija latine.

Écrit en ``unittest`` (stdlib) pour rester exécutable sans dépendance lourde :

    python -m unittest tests.test_recommendation -v

Les tests sont également compatibles pytest si présent.
"""
from __future__ import annotations

import unittest

from rag.recommendation import PROGRAMME_LABELS, infer_programme


class TestRapportTable45(unittest.TestCase):
    """Les SIX cas exacts du tableau 4.5 du rapport (tests de démonstration).

    Ces six lignes sont présentées comme « réussies » dans le rapport : ce test
    en est désormais la preuve exécutable.
    """

    def test_femme_au_foyer_gateaux(self) -> None:
        self.assertEqual(
            infer_programme("je suis femme au foyer, je fais des gâteaux"),
            "Lalla_Home",
        )

    def test_cooperative_darija(self) -> None:
        # Cas historiquement en échec : « cooperative » seule doit suffire.
        self.assertEqual(
            infer_programme("bghit nbi3 lmontojat dyali f cooperative"),
            "Twiza_Market",
        )

    def test_etudiant_robotique(self) -> None:
        self.assertEqual(
            infer_programme("étudiant passionné de robotique"),
            "Robotika",
        )

    def test_pme_b2b(self) -> None:
        self.assertEqual(
            infer_programme("PME qui vise des marchés B2B"),
            "Wajed",
        )

    def test_khemisset_agriculture(self) -> None:
        self.assertEqual(
            infer_programme("projet à Khémisset, agriculture"),
            "INDH_Khemisset",
        )

    def test_artisan_atelier_vente_en_ligne(self) -> None:
        self.assertEqual(
            infer_programme("artisan, atelier, vendre en ligne"),
            "CraftPreneur",
        )


class TestCouvertureProgrammes(unittest.TestCase):
    """Au moins un cas représentatif par programme recommandable."""

    def test_digipreneur(self) -> None:
        self.assertEqual(
            infer_programme("je veux un business en ligne sur les réseaux sociaux"),
            "Digipreneur",
        )

    def test_boostjob(self) -> None:
        self.assertEqual(
            infer_programme("je cherche un emploi salarié, j'ai un CV à jour"),
            "BoostJob",
        )

    def test_fikra(self) -> None:
        self.assertEqual(
            infer_programme("j'ai une idée de startup à valider, par où commencer ?"),
            "Fikra",
        )

    def test_banque_projets_sans_idee(self) -> None:
        self.assertEqual(
            infer_programme("je n'ai pas d'idée précise, je veux me lancer"),
            "Banque_projets",
        )

    def test_banque_projets_cle_en_main(self) -> None:
        self.assertEqual(
            infer_programme("je cherche un projet clé en main"),
            "Banque_projets",
        )

    def test_tamwil(self) -> None:
        self.assertEqual(
            infer_programme("j'ai besoin d'un financement bancaire et d'un business plan"),
            "Tamwil",
        )

    def test_fundpreneur_indh(self) -> None:
        self.assertEqual(
            infer_programme("projet social communautaire avec dossier de financement INDH"),
            "Fundpreneur_INDH",
        )

    def test_indh_generique(self) -> None:
        # Mention de l'INDH sans déclencheur spécifique (ni Khemisset, ni
        # dossier/financement social) => programme INDH générique.
        self.assertEqual(
            infer_programme("projet local rattaché à l INDH"),
            "INDH",
        )

    def test_cfye_jeune_diplome(self) -> None:
        self.assertEqual(
            infer_programme("j'ai 25 ans, diplômé sans expérience, je veux démarrer mon activité"),
            "CFYE",
        )

    def test_twiza_market_explicite(self) -> None:
        self.assertEqual(
            infer_programme("je veux rejoindre Twiza Market pour ma coopérative"),
            "Twiza_Market",
        )

    def test_twiza_market_solidaire(self) -> None:
        self.assertEqual(
            infer_programme("je veux vendre mes produits, marketplace solidaire et collectif"),
            "Twiza_Market",
        )


class TestPriorites(unittest.TestCase):
    """Les règles ordonnées : une règle prioritaire l'emporte sur une plus large."""

    def test_khemisset_avant_twiza(self) -> None:
        # Une coopérative à Khémisset reste un projet LOCAL prioritaire.
        self.assertEqual(
            infer_programme("coopérative agricole à Khémisset"),
            "INDH_Khemisset",
        )

    def test_khemisset_avant_twiza_femmes(self) -> None:
        self.assertEqual(
            infer_programme("coopérative de femmes à Khémisset"),
            "INDH_Khemisset",
        )

    def test_pme_cooperative_b2b_reste_wajed(self) -> None:
        # Une PME existante visant le B2B relève de Wajed, pas de Twiza, même si
        # le mot « coopérative » apparaît dans la phrase.
        self.assertEqual(
            infer_programme("PME avec une coopérative qui vise des marchés B2B"),
            "Wajed",
        )

    def test_craftpreneur_avant_digipreneur(self) -> None:
        # Produit physique + vente en ligne => CraftPreneur (l'artisanat bloque
        # le rattachement à Digipreneur).
        self.assertEqual(
            infer_programme("je vends mes produits artisanaux en ligne dans ma boutique"),
            "CraftPreneur",
        )

    def test_lalla_home_avant_craftpreneur(self) -> None:
        # Pâtisserie à la maison => Lalla Home (et non CraftPreneur).
        self.assertEqual(
            infer_programme("femme au foyer qui fait de la pâtisserie à la maison"),
            "Lalla_Home",
        )


class TestDarija(unittest.TestCase):
    """Phrases réalistes en darija latine."""

    def test_cooperative_nssa(self) -> None:
        self.assertEqual(
            infer_programme("ana 3andi cooperative dyal nssa"),
            "Twiza_Market",
        )

    def test_robotika_darija(self) -> None:
        self.assertEqual(
            infer_programme("ana talib bghit ne9ra robotique w programmation"),
            "Robotika",
        )


class TestCasNeutres(unittest.TestCase):
    """Cas où aucune règle ne s'applique : le moteur renvoie None proprement."""

    def test_texte_vide(self) -> None:
        self.assertIsNone(infer_programme(""))

    def test_salutation_sans_signal(self) -> None:
        self.assertIsNone(infer_programme("bonjour, comment ça va ?"))


class TestTokensValides(unittest.TestCase):
    """Tout token renvoyé doit appartenir au référentiel des 14 programmes."""

    def test_tous_les_tokens_connus(self) -> None:
        phrases = [
            "je suis femme au foyer, je fais des gâteaux",
            "bghit nbi3 lmontojat dyali f cooperative",
            "étudiant passionné de robotique",
            "PME qui vise des marchés B2B",
            "projet à Khémisset, agriculture",
            "artisan, atelier, vendre en ligne",
            "je veux un business en ligne",
            "je cherche un emploi salarié",
            "j'ai une idée de startup à valider",
            "je cherche un projet clé en main",
            "financement bancaire et business plan",
            "projet social communautaire dossier INDH",
            "jeune diplômé qui veut démarrer son activité",
        ]
        for phrase in phrases:
            token = infer_programme(phrase)
            if token is not None:
                self.assertIn(token, PROGRAMME_LABELS, f"Token inconnu pour : {phrase!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
