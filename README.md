# Evidencia zimného rezu jadrovín – Danubius Fruct

Webová evidencia zimného rezu jabloní a hrušiek (záznamy strihačov, plnenie normy, schvaľovanie dní, odmeny, výplaty).

- Stránka: `index.html` (GitHub Pages). Prihlásenie e-mailom a heslom (Firebase Authentication).
- Dáta: Firebase Firestore (europe-west3). **V tomto repozitári nie sú žiadne dáta** – len kód stránky. Konfigurácia Firebase v `index.html` nie je tajná; prístup k dátam chránia prihlásenie a pravidlá `firestore.rules`.

## Role

| Rola | Čo môže |
|---|---|
| správca (`admin`) | všetko vrátane používateľov, obednej prestávky a mazania fotiek |
| zapisovateľ (`zapisovatel`) | záznamy (v neschválených dňoch), strihači, normy a sadzby parciel, základná sadzba, schvaľovanie a odomykanie dní, výpočet odmeny, ručné hodinovky, mená na listine, všetky exporty, nahrávanie fotiek |
| čitateľ (`citatel`) | len prezerá výkon a plnenie, bez odmien, sadzieb a výplat |
| čitateľ s mzdami (`citatel_mzdy`) | len prezerá, vrátane odmien a výplat |
| zablokovaný (`zablokovany`) | bez prístupu |

## Pravidlá databázy

Obsah `firestore.rules` treba vložiť do Firebase konzoly: Firestore Database → Rules → Publish. Po každej zmene súboru ich publikovať znova.

## Zálohy a výmena dát s Claude

Správca: „Používatelia a dáta“ → **Exportovať dáta (JSON)** stiahne celú evidenciu. Rovnakým tvarom súboru sa dajú dáta **importovať** (dokumenty s rovnakým ID sa prepíšu).
