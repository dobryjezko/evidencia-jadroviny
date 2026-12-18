# Evidencia zimného rezu jadrovín – Danubius Fruct

Webová evidencia zimného rezu jabloní a hrušiek (záznamy strihačov, plnenie normy, schvaľovanie dní, odmeny, výplaty).

- Stránka: `index.html` (GitHub Pages). Prihlásenie e-mailom a heslom (Firebase Authentication).
- Dáta: Firebase Firestore (europe-west3). **V tomto repozitári nie sú žiadne dáta** – len kód stránky. Konfigurácia Firebase v `index.html` nie je tajná; prístup k dátam chránia prihlásenie a pravidlá `firestore.rules`.

## Role

| Rola | Čo môže |
|---|---|
| správca (`admin`) | všetko: výpočet odmeny, normy a sadzby, používatelia, import/export |
| zapisovateľ (`zapisovatel`) | pridáva a upravuje záznamy v neschválených dňoch, pridáva strihačov, mení normy a sadzby parciel, mená na výplatnej listine a ručné hodinovky (nie v dni s vypočítanou odmenou); schvaľuje a odomyká dni (kým správca nevypočíta odmenu); exporty (denný PDF výkaz, výplatná listina, pásky, CSV, Excel); fotky formulárov |
| čitateľ (`citatel`) | len prezerá výkon a plnenie, bez odmien, sadzieb a výplat |
| čitateľ s mzdami (`citatel_mzdy`) | len prezerá, vrátane odmien a výplat |
| zablokovaný (`zablokovany`) | bez prístupu |

## Pravidlá databázy

Obsah `firestore.rules` treba vložiť do Firebase konzoly: Firestore Database → Rules → Publish. Po každej zmene súboru ich publikovať znova.

## Zálohy a výmena dát s Claude

Správca: „Používatelia a dáta“ → **Exportovať dáta (JSON)** stiahne celú evidenciu. Rovnakým tvarom súboru sa dajú dáta **importovať** (dokumenty s rovnakým ID sa prepíšu).
