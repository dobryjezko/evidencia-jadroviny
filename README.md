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
| mzdár (`mzdar`) | vidí všetko vrátane odmien, výplat a fotiek formulárov, generuje výplatnú listinu, výplatné pásky a exporty (PDF, CSV, Excel); nič nemení. Po prihlásení sa otvorí záložka Výplaty |
| zablokovaný (`zablokovany`) | bez prístupu |

## Pravidlá databázy

Obsah `firestore.rules` treba vložiť do Firebase konzoly: Firestore Database → Rules → Publish. Po každej zmene súboru ich publikovať znova.

## Zálohy a výmena dát s Claude

Správca: „Používatelia a dáta“ → **Exportovať dáta (JSON)** stiahne celú evidenciu. Rovnakým tvarom súboru sa dajú dáta **importovať** (dokumenty s rovnakým ID sa prepíšu).

## Modul Slovberry – zimný rez (`slovberry.html`)

Samostatná mobilná stránka na zápis výkonu strihačov v Slovberry s.r.o. (náhrada papierového formulára ZR-DEN): sektor, ktorý sa strihá, aktuálna norma (min na medzeru a rastlinu), strihací návod, dvojice s časom a hotovými medzerami, plnenie normy hneď na mieste, prehľad po sektoroch, dňoch a ľuďoch, export pre palantír.

- Rovnaké prihlásenie ako evidencia jadrovín, **samostatné oprávnenie** `users/{uid}.sb_rola` (`admin`, `zapisovatel`, `citatel`). Správca evidencie (`rola: admin`) má v module automaticky rolu správcu a v Nastaveniach prideľuje prístup alebo vytvára účty len pre Slovberry (v jadrovinách bez prístupu).
- Dáta v oddelených kolekciách `sb_sektory`, `sb_navody`, `sb_strihaci`, `sb_dni` (pravidlá v `firestore.rules`).
- Zdroj: `zdroj/slovberry_src.html` (konfigurácia Firebase sa vkladá namiesto `__CFG__`).
