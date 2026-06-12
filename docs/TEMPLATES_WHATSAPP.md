# Déclaration des templates WhatsApp (Meta Business Manager)

Hors de la fenêtre de 24 h, Meta exige un **template pré-approuvé** pour tout
envoi WhatsApp. ESTIA en utilise **12** (4 déclencheurs × 3 langues). Les noms
ci-dessous **doivent correspondre exactement** à ceux déclarés dans le code
(`backend/notifications/templates.py`), sinon le provider Meta renverra une
erreur et l'envoi ressortira en `failed`.

| Déclencheur        | FR                        | AR                        | Darija                        |
| ------------------ | ------------------------- | ------------------------- | ----------------------------- |
| Lead créé          | `lead_confirmation_fr`    | `lead_confirmation_ar`    | `lead_confirmation_darija`    |
| Changement d'étape | `stage_changed_fr`        | `stage_changed_ar`        | `stage_changed_darija`        |
| Présélection       | `lead_qualified_fr`       | `lead_qualified_ar`       | `lead_qualified_darija`       |
| Campagne générique | `campaign_generic_fr`     | `campaign_generic_ar`     | `campaign_generic_darija`     |

- **Catégorie** : `UTILITY` pour les trois premiers (transactionnels).
  `MARKETING` pour `campaign_generic_*` (promotionnel).
- **Code langue Meta** : `fr` (français), `ar` (arabe), `ar_MA` (darija).
  Mapping appliqué automatiquement par le code (`MetaCloudProvider._meta_lang_code`).
- **Paramètres** : positionnels `{{1}}`, `{{2}}`, `{{3}}` dans l'ordre indiqué.

---

## 1. Lead créé — `lead_confirmation_*`

Paramètres : `{{1}}` = nom, `{{2}}` = programme. Catégorie **UTILITY**.

**`lead_confirmation_fr`** (langue `fr`) :
```
Bonjour {{1}},

Merci pour votre intérêt pour le programme {{2}} de Station A. Votre demande a bien été enregistrée — ESTIA reviendra vers vous très vite.

À très bientôt,
L'équipe Station A
```

**`lead_confirmation_ar`** (langue `ar`) :
```
مرحبا {{1}}،

شكرا على اهتمامك ببرنامج {{2}} في Station A. تم تسجيل طلبك بنجاح، وسيتواصل معك فريقنا قريبا.

تحياتنا،
فريق Station A
```

**`lead_confirmation_darija`** (langue `ar_MA`) :
```
السلام {{1}} 👋

شكرا على الاهتمام ديالك ببرنامج {{2}} ف Station A. توصلنا بطلبك مزيان، و غادي نرجعو ليك دغيا.

تحياتنا،
Station A
```

---

## 2. Changement d'étape — `stage_changed_*`

Paramètres : `{{1}}` = nom, `{{2}}` = programme, `{{3}}` = nouvelle étape. Catégorie **UTILITY**.

**`stage_changed_fr`** (langue `fr`) :
```
Bonjour {{1}},

Votre dossier pour le programme {{2}} est passé à l'étape : « {{3}} ».

Nous restons à votre disposition pour toute question.

Station A
```

**`stage_changed_ar`** (langue `ar`) :
```
مرحبا {{1}}،

ملفك الخاص ببرنامج {{2}} انتقل إلى مرحلة: «{{3}}».

نحن في خدمتك لأي استفسار.

Station A
```

**`stage_changed_darija`** (langue `ar_MA`) :
```
أهلا {{1}} 👋

الملف ديالك ف برنامج {{2}} وصل لمرحلة جديدة: « {{3}} ».

إيلا عندك شي سؤال، حنا هنا.

Station A
```

---

## 3. Présélection — `lead_qualified_*`

Paramètres : `{{1}}` = nom, `{{2}}` = programme, `{{3}}` = lien Calendly. Catégorie **UTILITY**.

> Note : la checklist détaillée des documents est envoyée en **texte libre**
> (fenêtre 24 h) et par **email**. Le template approuvé reste volontairement
> concis et renvoie vers le lien de prise de rendez-vous.

**`lead_qualified_fr`** (langue `fr`) :
```
Bonjour {{1}},

Félicitations ! Votre dossier pour le programme {{2}} a été présélectionné par notre équipe.

Planifiez votre entretien téléphonique ici : {{3}}

Notre équipe vous contactera dans les 48 h pour confirmer le créneau.

L'équipe Station A
```

**`lead_qualified_ar`** (langue `ar`) :
```
مرحبا {{1}}،

تهانينا! تم اختيار ملفك لبرنامج {{2}} من طرف فريقنا.

حدد موعد مقابلتك الهاتفية هنا: {{3}}

سيتصل بك فريقنا خلال 48 ساعة لتأكيد الموعد.

فريق Station A
```

**`lead_qualified_darija`** (langue `ar_MA`) :
```
أهلا {{1}} 👋

مبروك! الملف ديالك ف برنامج {{2}} تم قبولو من طرف الفريق ديالنا.

حدد الميعاد ديالك للمقابلة هنا: {{3}}

الفريق ديالنا غادي يتصل بيك خلال 48 ساعة.

Station A
```

---

## 4. Campagne générique — `campaign_generic_*`

Paramètres : `{{1}}` = nom, `{{2}}` = programme. Catégorie **MARKETING**.

**`campaign_generic_fr`** (langue `fr`) :
```
Bonjour {{1}}, le programme {{2}} de Station A pourrait vous intéresser. Répondez à ce message pour en discuter avec ESTIA.
```

**`campaign_generic_ar`** (langue `ar`) :
```
مرحبا {{1}}، برنامج {{2}} في Station A قد يهمك. أجب على هذه الرسالة للتحدث مع ESTIA.
```

**`campaign_generic_darija`** (langue `ar_MA`) :
```
السلام {{1}}! برنامج {{2}} ف Station A يقدر يعجبك. جاوب على هاد الرسالة باش نهضرو مع ESTIA.
```

---

## Procédure de soumission et d'approbation

1. **Connexion** : [business.facebook.com](https://business.facebook.com) →
   *WhatsApp Manager* → onglet **Modèles de message** (Message Templates).
2. **Créer un modèle** :
   - **Nom** : reprendre exactement le nom du tableau (ex. `lead_confirmation_fr`).
     Meta impose des minuscules, chiffres et `_` uniquement — déjà respecté.
   - **Catégorie** : `UTILITY` (déclencheurs 1–3) ou `MARKETING` (campagne).
   - **Langue** : `fr`, `ar` ou `ar_MA` (darija) selon le suffixe.
3. **Corps (Body)** : coller le texte ci-dessus *tel quel*, avec les
   placeholders `{{1}}`, `{{2}}`, `{{3}}` dans l'ordre.
4. **Exemples de variables** : Meta demande un exemple par placeholder
   (ex. `{{1}}` = « Sanaa », `{{2}}` = « Lalla Home », `{{3}}` =
   « https://calendly.com/stationa »). Indispensable pour la validation.
5. **Soumettre** : l'approbation prend de **quelques minutes à 24 h**. Statut
   visible dans WhatsApp Manager : *En cours d'examen* → *Approuvé* / *Rejeté*.
6. **En cas de rejet** : les motifs fréquents sont un contenu trop promotionnel
   classé en UTILITY, ou des placeholders en début/fin de message. Ajuster et
   re-soumettre.

## Vérification côté code

Une fois les 12 templates **approuvés**, renseigner dans `.env` :

```
NOTIFY_WHATSAPP_PROVIDER=meta
WHATSAPP_TOKEN=EAAG...                 # token système Meta
WHATSAPP_PHONE_ID=123456789012345      # Phone Number ID
WHATSAPP_TEMPLATE_LANG=fr
```

Puis tester hors fenêtre 24 h avec `python scripts/test_notifications.py`
(numéro réel opt-in). Le statut attendu est `sent` ; un `failed` avec
« template name does not exist » signale un nom de template non approuvé ou
mal orthographié.
