/* Rettsøkonomi poll definitions. Loaded after config.js (shared Supabase config,
   vendored from teach/slides/) and before poll.js. Course content lives here;
   the widget/plumbing is shared. Norwegian — course is taught in Norwegian.

   SCAFFOLD (2026-08-11): one Predict→Reveal→Flip pair on optimal straff, to
   prove the shared toolkit end-to-end. Henrik extends per topic (strafferett,
   AML, kontrakt, sivilprosess). Pattern: teach/cross-cutting/interaction-ideas.md */

// Norwegian labels for the free-text poll UI (overrides poll.js English defaults).
window.POLL_I18N = { text: {
  tag: 'Avstemning · fritekst', responses: 'Svar:',
  show: 'Vis svar', hide: 'Skjul svar', scan: 'skann for å svare',
  waiting: 'Venter på svar …', none: 'Ingen svar ennå',
  hidden: function (n) { return n + ' svar — skjult (trykk R for å vise)' },
  placeholder: 'Skriv svaret ditt …', send: 'Send svar',
  hint: 'Skriv svaret ditt og trykk Send. Du kan endre det når som helst.',
  sent: 'Svaret ditt er sendt — du kan redigere og sende på nytt.', cleared: 'Svaret ditt er fjernet.',
  hintMulti: 'Skriv et svar og trykk Send. Send så mange du har — ett om gangen.',
  sentMulti: 'Sendt — send gjerne et svar til om du har flere.',
  numHint: 'Skriv et tall eller dra i glidebryteren. Du kan endre det når som helst.',
  numAnswer: function (v) { return 'Ditt svar: <b>' + v + '</b> — registrert.' },
  connected: function (room) { return 'Rom <b>' + room + '</b> · tilkoblet' },
  tagQuiz: 'Quiz', tagPoll: 'Avstemning', tagMulti: 'Avstemning · velg alle som passer',
  tagNumeric: 'Avstemning · dra for å svare',
  resultsShow: 'Vis resultater', resultsHide: 'Skjul resultater', revealAnswer: 'Vis fasit',
  scanVote: 'skann for å stemme', scanDrag: 'skann for å svare', mean: 'Gj.snitt:',
  tapOne: 'Trykk på et alternativ. Du kan endre det når som helst.',
  tapMulti: 'Trykk på alle som passer. Du kan endre valget når som helst.',
  choiceAnswer: function (a) { return 'Ditt svar: <b>' + a + '</b> — registrert.' },
  tapAddRemove: ' Trykk for å legge til eller fjerne.', connProblem: 'tilkoblingsproblem — last på nytt',
  connecting: 'kobler til …', waitingPresenter: 'Venter på at foreleseren starter en avstemning …',
  noPoll: 'Ingen aktiv avstemning akkurat nå — vent litt.',
  joinTitle: 'Bli med i avstemningen', joinCode: 'Romkode', joinBtn: 'Bli med',
  joinHint: 'Skriv romkoden som vises på skjermen.'
} }

window.POLLS = {
  // ===== Intro — free-text discussion prompt (bike right-of-way) =====
  regel_god: { type: 'choicetext', multi: true,
    question: 'Er dette en god regel? Hvorfor / hvorfor ikke?',
    desc: 'Bilen har ikke vikeplikt for en syklist som sykler over veien i gangfeltet.',
    options: [
      { key: 'A', text: 'God regel', color: 'good' },
      { key: 'B', text: 'Dårlig regel', color: 'bad' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg god eller dårlig, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },

  // Discussion / free-text prompts across the first block
  narko_legalisering: { type: 'poll', question: 'Burde salg av narkotika legaliseres?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  narko_argumenter: { type: 'choicetext', multi: true, question: 'Hvorfor / hvorfor ikke?',
    desc: 'Skriv ett argument, velg for eller mot og send – gjerne flere på begge sider.',
    options: [
      { key: 'A', text: 'For legalisering', color: 'good' },
      { key: 'B', text: 'Mot legalisering', color: 'bad' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg for eller mot, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – for begge sider.' },
  jenny_lonner: { type: 'quiz', question: 'Lønner det seg for Jenny å selge?',
    desc: 'G = 100 000 · P = 20 % · T = 300 000 kr',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },   // V = (1−0,2)·100 000 − 0,2·300 000 = 20 000 > 0
  straff_marked: { type: 'text', question: 'Hvordan påvirker straff markedet?',
    placeholder: 'Skriv din prediksjon …' },
  cba_verktoy: { type: 'text', question: 'Er nytte-kostnadsanalyse et godt verktøy?',
    placeholder: 'Kort begrunnelse …' },
  bilen_vikeplikt: { type: 'quiz', question: 'Har bilen vikeplikt?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }, { key: 'C', text: 'Vet ikke' }],
    correct: 'B' },

  nka_nyre: { type: 'quiz',
    question: 'Jon — som er rikere enn Tea — får nyre først. Nytte-kostnadsanalyse:',
    options: [
      { key: 'A', text: 'Nytten er høyere enn kostnaden' },
      { key: 'B', text: 'Nytten er lik kostnaden' },
      { key: 'C', text: 'Nytten er lavere enn kostnaden' } ],
    correct: 'A' },   // Kaldor-Hicks-svaret; rik verdsetter penger mindre, WTP 200k > 100k
  nka_fordeling: { type: 'poll',   // the debatable "?" argument — poll before discussing
    question: 'Fører prosjekter som oppfyller Kaldor-Hicks-kriteriet over tid til en likere fordeling av ressursene?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },

  // ===== Hvitvasking (1ml.tex) — the two Mentimeter slots with explicit options =====
  hv_strafferamme: { type: 'quiz',
    question: 'Hvis strafferammen for hvitvasking øker fører det til:',
    options: [
      { key: 'A', text: 'Mer bedragerier' },
      { key: 'B', text: 'Færre bedragerier' },
      { key: 'C', text: 'Ingen endring' } ],
    correct: 'B' },
  hv_handlinger: { type: 'poll', multi: true,
    question: 'Hvilke av disse handlingene burde defineres som hvitvasking?',
    options: [
      { key: 'A', text: 'Få en pose kontanter til oppbevaring, men brenne dem i peisen' },
      { key: 'B', text: 'Oppsøke David med instrukser om å overføre pengene videre' },
      { key: 'C', text: 'Få en venn til å bistå en kamerat i noe du tror kan være hvitvasking' },
      { key: 'D', text: 'Motta betaling for å la konto brukes til hvitvasking, men varsle politiet' } ] },

  // ===== Hvitvasking — numeric: prisen på hvitvasking (David-eksempelet) =====
  // Predict→Reveal→Flip pair: with punishment the willing price is 250 000; remove
  // punishment and it collapses to 0. Same slider range so the two live histograms
  // are directly comparable (the class watches the price drop). max=400 000 keeps
  // 250 000 off the mid-scale tick so the axis doesn't telegraph the answer.
  hv_betaling: { type: 'numeric',
    question: 'Straffen for hvitvasking av 17 mill. er 1 mill. i bot, og sannsynligheten for å bli oppdaget er 20 %. Hvor mye skal David ha betalt for å stille kontoen til disposisjon?',
    min: 0, max: 400000, step: 10000, unit: ' kr',
    correct: 250000, answerLabel: '250 000' },   // V=(1−0,2)G − 0,2·1 000 000 > 0 ⇒ G > 250 000
  hv_gratis: { type: 'numeric',
    question: 'Anta at hvitvasking ikke er straffbart. Hvor mye skal David ha betalt for å stille kontoen til disposisjon?',
    min: 0, max: 400000, step: 10000, unit: ' kr',
    correct: 0, answerLabel: 'Gratis' },   // ingen straffrisiko ⇒ villig gratis
  hv_profitt: { type: 'quiz',
    question: 'Fører kriminalisering av hvitvasking til mer eller mindre profitt for hvitvaskere?',
    options: [{ key: 'A', text: 'Mer' }, { key: 'B', text: 'Mindre' }],
    correct: 'A' },   // straff gjør hvitvasking dyrt ⇒ mer profitt til (de gjenværende) hvitvaskere
  // choicetext (narko_argumenter-style): collect arguments per side. Neutral colors
  // (bar/accent3, not good/bad) — bot vs fengsel has no normative "right" column.
  hv_bot_fengsel: { type: 'choicetext', multi: true,
    question: 'Burde hvitvasking straffes med bot eller fengsel?',
    desc: 'Skriv ett argument, velg bot eller fengsel og send – gjerne flere på begge sider.',
    options: [
      { key: 'A', text: 'Bot', color: 'bar' },
      { key: 'B', text: 'Fengsel', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg bot eller fengsel, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  // choicetext: høyere straff til B vs lik straff. Neutral colors — the deck argues
  // both sides (higher: §338 «betydelig verdi»; equal: kan gjøre hvitvasking billigere).
  hv_straff_ab: { type: 'choicetext', multi: true,
    question: 'Burde B få høyere straff enn A?',
    desc: '«A» tjente 10 000 og «B» tjente 100 000 på å hvitvaske 1 million. Alt annet likt. Finn økonomiske argumenter.',
    options: [
      { key: 'A', text: 'Høyere straff til B', color: 'bar' },
      { key: 'B', text: 'Lik straff', color: 'accent3' } ],
    placeholder: 'Skriv ett økonomisk argument …',
    pickHint: 'Velg side, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  // quiz (not choicetext): the deck gives a definite answer (Ja) with reasoning —
  // predict→reveal. Følges av «Svar» + «Kravet i norsk rett» (sannsynlighetskravet).
  hv_uvitende: { type: 'quiz',
    question: 'Burde hvitvasker straffes selv om hen ikke vet at pengene kommer fra en straffbar handling?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },

  // ===== Eksamensøving 1 — Tyveri (diskuteres uke 2; eksempelsvar uke 3) =====
  // Open + intuition polls that scaffold the derivation; no `correct` marked — the
  // class finds the four samfunnsøkonomiske kostnader live (deck stops before them).
  ov1_teori: { type: 'text',
    question: 'Hvilken økonomisk teori kan vi bruke?',
    placeholder: 'Skriv din idé …' },
  ov1_kostnad: { type: 'poll',
    question: 'En tyv stjeler datautstyr for 100 000. Hva er de samfunnsøkonomiske kostnadene ved tyveriet?',
    options: [
      { key: 'A', text: 'Mindre enn 100 000' },
      { key: 'B', text: '100 000' },
      { key: 'C', text: 'Mer enn 100 000' } ] },
  ov1_galt: { type: 'text',
    question: 'Har tyveri virkelig ingen samfunnsøkonomisk kostnad? Hva er galt med resonnementet?',
    placeholder: 'Skriv ett argument …' },

  // ===== Eksamensøving 2 — Skatteunndragelse (diskuteres uke 3) =====
  ov2_oppdage: { type: 'text',
    question: 'Hvorfor burde skatteunndragelser som er vanskelige å oppdage straffes mer?',
    placeholder: 'Skriv din idé …' },
  ov2_belop: { type: 'text',
    question: 'Hvorfor burde større skatteunndragelser straffes hardere?',
    placeholder: 'Skriv din idé …' },

  // ===== Eksamensøving 3 — Beviskrav (diskuteres uke 4) =====
  ov3_beviskrav: { type: 'text',
    question: 'Hvorfor er beviskravet høyere i straffesaker enn i sivile saker?',
    placeholder: 'Skriv din idé …' },
  ov3_kostnad: { type: 'text',
    question: 'Hva er den samfunnsøkonomiske kostnaden ved en domfellelse — i en straffesak vs. en sivil sak?',
    placeholder: 'Skriv ett argument …' },

  // ===== Antihvitvasking / AML (2aml.tex) — the five Mentimeter slots with options =====
  aml_hva_gjor_du: { type: 'text',
    question: 'Du jobber med AML i DNB med mål om å bekjempe kriminalitet. Hva gjør du?',
    placeholder: 'Skriv hva du ville gjort …' },
  aml_kontanter: { type: 'text',
    question: 'Hvorfor er uttak av kontanter mistenkelig?',
    placeholder: 'Skriv ett argument …' },
  aml_diamanter: { type: 'text',
    question: 'Hvorfor er kjøp av diamanter mistenkelig?',
    placeholder: 'Skriv ett argument …' },
  aml_smurf_strategi: { type: 'text',
    question: 'Hva er optimal strategi for hvitvasker?',
    desc: 'Banken rapporterer alle transaksjoner over $10,000.',
    placeholder: 'Skriv din prediksjon …' },
  aml_hvorfor_bank: { type: 'text',
    question: 'Hvorfor skal bankene betale for AML?',
    placeholder: 'Skriv ett argument …' },
  aml_selskaper: { type: 'quiz',
    question: 'Hvilke selskaper burde banken overvåke?',
    options: [
      { key: 'A', text: 'Kun stråselskaper' },
      { key: 'B', text: 'Mest stråselskaper' },
      { key: 'C', text: 'Like mye alle selskaper' },
      { key: 'D', text: 'Mest reelle selskaper' },
      { key: 'E', text: 'Kun reelle selskaper' } ],
    correct: 'B' },
  aml_smurfing: { type: 'quiz',
    question: 'Banken burde overvåke',
    options: [
      { key: 'A', text: 'Kun store transaksjoner' },
      { key: 'B', text: 'Mest store transaksjoner' },
      { key: 'C', text: 'Alle transaksjoner like mye' },
      { key: 'D', text: 'Mest små transaksjoner' },
      { key: 'E', text: 'Kun små transaksjoner' } ],
    correct: 'B' },
  aml_sjekk_forst: { type: 'quiz',
    question: 'Hvilken transaksjon burde du sjekke først?',
    options: [
      { key: 'A', text: 'En transaksjon som med 50% sannsynlighet er hvitvasking' },
      { key: 'B', text: 'En transaksjon som med 10% sannsynlighet er hvitvasking' } ],
    correct: 'A' },
  aml_risiko: { type: 'quiz',
    question: 'Hvilken transaksjon har størst «risiko» for hvitvasking?',
    options: [
      { key: 'A', text: 'Et innskudd av 100 kr som med 50% sannsynlighet er hvitvasking' },
      { key: 'B', text: 'Et salg av en eiendom for 10 millioner som med 10% sannsynlighet er hvitvasking' } ],
    correct: 'B' },
  aml_hvem_betaler: { type: 'quiz',
    question: 'Hvem betaler i praksis for AML?',
    options: [
      { key: 'A', text: 'Bankens eiere' },
      { key: 'B', text: 'Bankens kunder' },
      { key: 'C', text: 'Bankens ansatte' },
      { key: 'D', text: 'Skattebetalerne' } ],
    correct: 'B' },

  // ===== Block C (kontrakt) — ported 2026-08-23 =====
  // ===== Case: Forretninger i India (del I) — 04-contract/2india =====
  india_bor_investere: { type: 'quiz',
    question: 'Bør Telenor investere?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'B' },   // Unitech har insentiver til å stjele de 100 Telenor investerte
  india_organisere: { type: 'text',
    question: 'Anta at kontrakter ikke kan håndheves i India. Hvordan bør Telenor organisere virksomheten sin i India?' },
  india_lose_problem: { type: 'text',
    question: 'Hvordan kan vi løse dette problemet?',
    desc: 'Enhver reell utveksling er forsinket: én part må yte før den andre.' },
  // ===== Kontraktsrett (1contract.tex) — ask-the-room moments =====
  kontrakt_hvorfor: { type: 'text',
    question: 'Hvorfor trenger de en kontrakt?',
    desc: 'Marte vil kjøpe en seilbåt av Peder, som krever forskudd før han bygger båten.',
    placeholder: 'Skriv din idé …' },
  kontrakt_gode_avtaler: { type: 'text',
    question: 'Er avtaler alltid bra?',
    desc: 'Finnes det tilfeller der vi ikke ønsker at folk inngår avtaler?',
    placeholder: 'Skriv din idé …' },
  // choicetext: two clear sides, no normative "right" column (it depends on
  // transportkostnadene) → neutral colors bar/accent3. Følges av «Svar»-slide.
  kontrakt_levering: { type: 'choicetext', multi: true,
    question: 'Burde Marte hente båten, eller burde Peder levere den?',
    desc: 'Marte i Oslo kjøper en seilbåt av Peder i Kristiansand. Velg en side og skriv et argument – gjerne flere på begge sider.',
    options: [
      { key: 'A', text: 'Marte henter', color: 'bar' },
      { key: 'B', text: 'Peder leverer', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg en side, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  // opinion Ja/Nei gut-check on the used-car slide: most say Nei → motiverer
  // «Hvordan kan selgeren overbevise deg …» (asymmetrisk informasjon). No correct.
  kontrakt_ville_kjopt: { type: 'poll',
    question: 'Ville du kjøpt bilen?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  kontrakt_overbevise: { type: 'text',
    question: 'Hvordan kan selgeren overbevise deg om at bilen er god som ny?',
    placeholder: 'Skriv din idé …' },
  // numeric: Nash split-the-difference = 225 000. Range 200 000–260 000 holds the
  // answer OFF the mid-scale tick (230 000) so the axis doesn't telegraph it.
  // Følges av «Svar»-slide (225 000 = «møtes på midten»).
  kontrakt_forhandling: { type: 'numeric',
    question: 'Hvilken pris tror dere blir forhandlet frem?',
    desc: 'Du vil ikke betale mer enn 250 000 for bilen. Selgeren vil ikke selge for mindre enn 200 000 (verdien av å beholde bilen og selge den til en annen).',
    min: 200000, max: 260000, step: 5000,
    unit: ' kr', correct: 225000, answerLabel: '225 000' },
  kontrakt_rema: { type: 'text',
    question: 'Hvorfor skjer ikke dette i praksis?',
    desc: 'Nash-forhandling tilsier at en som verdsetter en pose potetgull til 36 kr burde få den for 33 kr.',
    placeholder: 'Skriv din idé …' },
  // ===== Omdømme (4omdomme.tex, block C) — two open ask-the-room prompts =====
  omdomme_taxi: { type: 'text',
    question: 'Hvilke faktorer gjør omdømmekostnaden ved å komme for sent så høy at du tar en dyr taxi?',
    desc: 'Du holder på å komme for sent til et forretningsmøte.',
    placeholder: 'Skriv én faktor …' },
  omdomme_trussel: { type: 'text',
    question: 'Når er trusselen troverdig?',
    desc: 'En foreleser truer med å slutte med videoopptak om under 20 møter i forelesning.',
    placeholder: 'Skriv ett argument …' },
  // ===== Case: Forretninger i India, del II (3relations.tex) — relasjonelle kontrakter =====
  // Two near-identical Menti slots (levere Lisens 1 / Lisens 2) → quiz Ja/Nei, both keep
  // their «Svar» flip; the finite-game Menti → quiz 0/1/2/3 (fasit 0, backward induction).
  relasjon_levere_lisens1: { type: 'quiz',
    question: 'Har Unitech insentiver til å levere Lisens 1?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },   // tapet ved å miste forholdet (450) > gevinsten ved å bryte (50)
  relasjon_levere_lisens2: { type: 'quiz',
    question: 'Har Unitech insentiver til å levere Lisens 2?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },   // samme argument som Lisens 1: 450 > 50
  relasjon_antall_lisenser: { type: 'quiz',
    question: 'Hvor mange lisenser vil de samarbeide om?',
    options: [{ key: 'A', text: '0' }, { key: 'B', text: '1' }, { key: 'C', text: '2' }, { key: 'D', text: '3' }],
    correct: 'A' },   // endelig spill ⇒ baklengs induksjon kollapser samarbeidet til 0
  // Three Diskusjon prompts → choicetext (pick a side + type «hvorfor»), each keeping its
  // Diskusjon + «Eksempel på svar» slides as the flip. Neutral colors (bar/accent3) — framed
  // as discussion, the eksempelsvar is an illustration, not a marked fasit.
  relasjon_liten_stor: { type: 'choicetext', multi: true,
    question: 'Bør de velge en liten eller stor lisens som sin første?',
    desc: 'Telenor og Unitech kan velge en liten eller stor lisens som den første de samarbeider om. Velg side og skriv hvorfor.',
    options: [
      { key: 'A', text: 'Liten lisens', color: 'bar' },
      { key: 'B', text: 'Stor lisens', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg liten eller stor, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  relasjon_konkurranse: { type: 'choicetext', multi: true,
    question: 'Bør Telenor stole mer eller mindre på Unitech når konkurransen øker?',
    desc: 'Økt konkurranse i indisk telekom presser profitten per lisens. Velg side og skriv hvorfor.',
    options: [
      { key: 'A', text: 'Mer', color: 'bar' },
      { key: 'B', text: 'Mindre', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg mer eller mindre, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  relasjon_startkostnad: { type: 'choicetext', multi: true,
    question: 'Hvilket alternativ bør Telenor velge?',
    desc: 'Å etablere partnerskapet mellom Telenor og Unitech krever en startkostnad på 100. Velg alternativ og skriv hvorfor.',
    options: [
      { key: 'A', text: 'Begge betaler 50 av startkostnaden', color: 'bar' },
      { key: 'B', text: 'Telenor betaler hele startkostnaden mot 5 mer i fortjeneste per lisens', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg alternativ, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  // ===== Anti-korrupsjon: Kongsberg i Romania (5romania.tex, Forelesning 10) =====
  // Discussion-heavy case; every Diskusjon/Mentimeter ask-the-room is a live poll.
  romania_compliance_selgere: { type: 'text',
    question: 'Hvordan kan Kongsberg sikre at selgerne ikke bestikker utenlandske tjenestemenn?',
    desc: 'Se for deg at du er selskapets compliancesjef.',
    placeholder: 'Skriv ett tiltak …' },
  romania_naiv_fungere: { type: 'poll',
    question: 'Tror du denne tilnærmingen ville fungere?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  romania_hva_galt: { type: 'text',
    question: 'Hva kan gå galt?',
    desc: '«Vi ønsker å selge fly til hæren, er det en måte vi kan få dette til?»',
    placeholder: 'Skriv ett problem …' },
  romania_faa_kontrakt: { type: 'quiz',
    question: 'Vil du få kontrakten ved å bestikke ministeren?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'B' },   // ministeren foretrekker fortsatt å gi kontrakten til en venn (50 > 0)
  romania_tillit_losning: { type: 'text',
    question: 'Hvordan kan du løse tillitsproblemene og lykkes med å bestikke ministeren?',
    placeholder: 'Skriv ett forslag …' },
  romania_lykkes_bestikke: { type: 'text',
    question: 'Hvordan kan du lykkes med å bestikke ministeren?',
    placeholder: 'Skriv ett forslag …' },
  romania_stole_agent: { type: 'text',
    question: 'Hvordan kan du være sikker på at agenten faktisk bestikker ministeren?',
    placeholder: 'Skriv ett forslag …' },
  romania_compliance_tredjepart: { type: 'text',
    question: 'Hvordan kan Kongsberg sikre at tredjeparter ikke bestikker utenlandske tjenestemenn?',
    desc: 'Se for deg at du er selskapets compliancesjef.',
    placeholder: 'Skriv ett tiltak …' },
  romania_forbud_agenter: { type: 'text',
    question: 'Kongsberg forbød agentavtaler. Hvordan kan du fortsatt klare å bestikke ministeren?',
    placeholder: 'Skriv ett forslag …' },
  romania_unnga_underlev: { type: 'text',
    question: 'Hvordan kan du unngå bestikkelser begått av dine underleverandører?',
    desc: 'Se for deg at du er Kongsbergs compliancesjef.',
    placeholder: 'Skriv ett tiltak …' },

  // ===== Blocks D+E (litigation + review) — ported 2026-08-23 =====
  // ===== Sivilprosess (prosess.html) =====
  prosess_saksoke: { type: 'quiz',
    question: 'Burde Marte saksøke Peder?',
    desc: 'Tvistesum 150 000 · Marte vinner med 70 % · totale saksomkostninger 32 000.',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },   // forventet nettoverdi = 0,7·150000 − 0,3·32000 = 95 400 > 0
  prosess_peder_valg: { type: 'poll',
    question: 'Anta Marte saksøker. Hva vil Peder gjøre?',
    desc: 'Tvistesum 150 000 · Marte vinner med 70 % · totale saksomkostninger 32 000.',
    options: [{ key: 'A', text: 'Innfri kravet på 150 000' },
              { key: 'B', text: 'La saken bli avgjort av retten' }] },
  prosess_peder_forlik: { type: 'numeric',
    question: 'Hva er det høyeste beløpet Peder er villig til å betale i et forlik?',
    desc: 'Tvistesum 150 000 · Marte vinner med 70 % · totale saksomkostninger 32 000.',
    min: 0, max: 160000, step: 5000, unit: ' kr',
    correct: 127400, answerLabel: '127 400' },   // 0,7·150000 + 0,3·0 + 0,7·32000 (unngår å tape kostnadene)
  prosess_marte_forlik: { type: 'numeric',
    question: 'Hva er det laveste beløpet Marte er villig til å motta i et forlik?',
    desc: 'Tvistesum 150 000 · Marte vinner med 70 % · totale saksomkostninger 32 000.',
    min: 0, max: 160000, step: 5000, unit: ' kr',
    correct: 95400, answerLabel: '95 400' },   // 0,7·150000 − 0,3·32000
  prosess_forlik_blir: { type: 'quiz',
    question: 'Hva tror dere forliket blir?',
    desc: 'Tvistesum 150 000 · Marte vinner med 70 % · totale saksomkostninger 32 000.',
    options: [{ key: 'A', text: '127 400' }, { key: 'B', text: '111 400' }, { key: 'C', text: '95 400' }],
    correct: 'B' },   // Nash: (95 400 + 127 400)/2 = 111 400 = «møtes på midten»
  prosess_hvorfor_ikke_forlik: { type: 'text',
    question: 'Så hvorfor inngår ikke alle forlik?',
    placeholder: 'Skriv din idé …' },
  prosess_overbevisende: { type: 'choicetext', multi: true,
    question: 'Er dette en overbevisende forklaring på rettssaker?',
    desc: 'Ulik optimisme drevet av forskjellig tilgang til bevis og argumenter. Skriv ett argument, velg side og send – gjerne flere på begge sider.',
    options: [
      { key: 'A', text: 'Overbevisende', color: 'bar' },
      { key: 'B', text: 'Ikke overbevisende', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg side, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  prosess_enig_asym: { type: 'poll',
    question: 'Er du enig i at søksmål sannsynligvis ikke skyldes asymmetrisk informasjon?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  prosess_argumenter_asym: { type: 'text',
    question: 'Kan du finne argumenter for at søksmål likevel kan skyldes asymmetrisk informasjon?',
    placeholder: 'Skriv din idé …' },
  // ===== Case: Minoritetsvern i aksjeselskaper (2rokke.tex, Forelesning 12 / økt 11) =====
  // Røkke/Aker-saken. Hver Diskusjon/Spørsmål ask-the-room er en live poll; Svar-sliden er beholdt som flip.
  // Rene brainstorm-spørsmål = text; «Burde din klient saksøke?» har fasit (Ja) = quiz.
  rokke_hvorfor_ulovlig: { type: 'text',
    question: 'Hvorfor var det Røkke ble beskyldt for, ulovlig?',
    desc: 'Røkke ble beskyldt for å ha solgt fem datterselskaper fra Aker ASA til Aker Solutions til overpris.',
    placeholder: 'Skriv din idé …' },
  rokke_kollega_rett: { type: 'text',
    question: 'Under hvilke betingelser har kollegaen din rett?',
    desc: 'Kollegaen hevder at muligheten til å saksøke er tilstrekkelig til å beskytte klientens interesser.',
    placeholder: 'Skriv én betingelse …' },
  rokke_faktorer_soksmal: { type: 'text',
    question: 'Hvilke faktorer påvirker hvor effektive søksmål er i å gi Røkke insentiver til likebehandling?',
    placeholder: 'Skriv én faktor …' },
  rokke_saksoke_troverdig: { type: 'quiz',
    question: 'Burde din klient saksøke?',
    desc: 'Tap på 1 mill. (10 % eierandel, selskapet tappet for 10 mill.). Sannsynlighet for å vinne: 70 %. Saksomkostninger: 500 000, betalt av taperen.',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'A' },   // 1·0,7 − 0,5·0,3 = 0,55 > 0
  rokke_forlik_faktorer: { type: 'text',
    question: 'Hvilke faktorer avgjør størrelsen på et forlik?',
    placeholder: 'Skriv én faktor …' },
  rokke_andre_faktorer_samarbeid: { type: 'text',
    question: 'Hvilke andre faktorer påvirker om klienten bør inngå samarbeid med Røkke?',
    placeholder: 'Skriv én faktor …' },
  rokke_raad_klient: { type: 'text',
    question: 'Hvilke råd ville du gitt klienten om hun inngår samarbeidet?',
    placeholder: 'Skriv ett råd …' },
  // ===== Markedet for advokattjenester (3lawyer.tex, Forelesning 11 / course.json sesjon 12) =====
  // Every Diskusjon/Mentimeter ask-the-room is a live poll; each keeps its following
  // Svar/answer slide as the flip. Graded asks (klar fasit) = quiz+correct; rene
  // prediksjoner uten fasit = poll; det tosidige argumentet = choicetext. Lean/neutral.
  advokat_faktorer_timer: { type: 'text',
    question: 'Hvilke faktorer avgjør hvor mange timer du ønsker at advokaten skal jobbe?',
    desc: 'Advokaten er villig til å jobbe for NOK 5 000 per time.',
    placeholder: 'Skriv én faktor …' },
  advokat_timer_klient: { type: 'numeric',
    question: 'Hvor mange timer vil du at advokaten skal jobbe?',
    desc: 'Advokaten koster NOK 5 000 per time. Du får NOK 5 millioner hvis du vinner saken.',
    min: 0, max: 110, step: 10, unit: ' timer',
    correct: 100, answerLabel: '100 timer' },
  advokat_hva_galt: { type: 'text',
    question: 'Hva kan gå galt?',
    desc: 'Kontrakten sier at advokaten skal jobbe 100 timer til NOK 5 000 per time.',
    placeholder: 'Skriv én ting …' },
  advokat_sikre_god_jobb: { type: 'text',
    question: 'Hvordan kan du sikre at advokaten gjør en god jobb og gir deg de riktige rådene?',
    placeholder: 'Skriv ett forslag …' },
  advokat_timer_advokat: { type: 'quiz',
    question: 'Hvor mange timer vil advokaten jobbe?',
    desc: 'Advokaten får 10 % av utfallet av saken. Hver time koster henne NOK 5 000.',
    options: [
      { key: 'A', text: 'Færre enn 100 timer' },
      { key: 'B', text: '100 timer' },
      { key: 'C', text: 'Mer enn 100 timer' } ],
    correct: 'A' },   // marginal fordel < 50 allerede ved 20 timer ⇒ jobber bare 20
  advokat_godta_forlik: { type: 'quiz',
    question: 'Bør du godta forlikstilbudet?',
    desc: 'Advokaten har jobbet 10 timer da leverandøren tilbyr forlik for NOK 1,7 millioner.',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }],
    correct: 'B' },   // ikke forlike (1,6 mill) > forlike (1,5 mill)
  advokat_advokat_rad: { type: 'quiz',
    question: 'Hva vil advokaten råde deg til?',
    desc: 'Advokaten har jobbet 10 timer da leverandøren tilbyr forlik for NOK 1,7 millioner.',
    options: [{ key: 'A', text: 'Forlike' }, { key: 'B', text: 'Ikke forlike' }],
    correct: 'A' },   // forlike gir advokaten 170k > 125k
  advokat_riktige_insentiver: { type: 'text',
    question: 'Er det mulig å gi advokaten de riktige insentivene?',
    placeholder: 'Skriv ditt svar …' },
  advokat_grunner_ikke_selge: { type: 'text',
    question: 'Er det noen grunner til at du ikke burde «selge» søksmålet ditt?',
    placeholder: 'Skriv én grunn …' },
  advokat_hvorfor_forbud: { type: 'text',
    question: 'Hvorfor er contingency fees ikke tillatt i Norge?',
    placeholder: 'Skriv din begrunnelse …' },
  advokat_flere_soksmal: { type: 'poll',
    question: 'Vil tillatelse av contingency fees i Norge føre til en økning i antall søksmål?',
    options: [
      { key: 'A', text: 'Ja' },
      { key: 'B', text: 'Nei' },
      { key: 'C', text: 'Ikke sikker' } ] },
  advokat_soksmal_hvorfor: { type: 'choicetext', multi: true,
    question: 'Hvorfor / hvorfor ikke?',
    desc: 'Skriv ett argument, velg økning eller reduksjon og send – gjerne flere på begge sider.',
    options: [
      { key: 'A', text: 'Økning', color: 'bar' },
      { key: 'B', text: 'Reduksjon', color: 'accent3' } ],
    placeholder: 'Skriv ett argument …',
    pickHint: 'Velg økning eller reduksjon, skriv argumentet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på begge sider.' },
  advokat_kombinasjon_fungere: { type: 'poll',
    question: 'Vil dette fungere?',
    desc: 'Vinner du saken får advokaten NOK 10 000 per time; taper du, NOK 2 000 per time.',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  advokat_store_firmaer: { type: 'text',
    question: 'Hvorfor er store advokatfirmaer så suksessfulle?',
    placeholder: 'Skriv én grunn …' },
  advokat_insentiv_problemer: { type: 'text',
    question: 'Kan du se noen problemer med disse insentivene?',
    desc: 'Partnerne må levere 2 000 fakturerbare timer til klientene årlig.',
    placeholder: 'Skriv ett problem …' },

  // ===== Øvinger 4-12 (discussion decks) — ported 2026-08-23 =====
  // ===== Eksamensøving 4 — AML (diskuteres; eksempelsvar løsningsuken) =====
  // Hints-only deck: no `correct` marked. ov4_teori = which economic theory (options,
  // no single right answer live); ov4_faktorer = open brainstorm of the factors that
  // determine how much AML reduces crime (this IS the 1a/1b/1c list — kept in the poll,
  // not revealed in the deck).
  ov4_teori: { type: 'poll', multi: true,
    question: 'Hvilken økonomisk teori kan vi bruke?',
    options: [
      { key: 'A', text: 'Markedsteori' },
      { key: 'B', text: 'Nytte-kostnadsanalyse' },
      { key: 'C', text: 'Spillteori' },
      { key: 'D', text: 'Teori om rasjonelle kriminelle' } ] },
  ov4_faktorer: { type: 'text',
    question: 'Hvilke faktorer avgjør hvor mye AML reduserer kriminalitet?',
    placeholder: 'Skriv din idé …' },
  // ===== Eksamensøving 6 — Innleie av tankskip (bareboat) — discussion polls =====
  // No `correct` on discussion polls (hints only; fasit lives in the løsning deck).
  ov6_teori: { type: 'text',
    question: 'Hvilken teori vil du bruke for å analysere forslaget?',
    placeholder: 'Skriv kort …' },
  ov6_vedlikehold_lavest: { type: 'poll',
    question: 'Når blir de totale vedlikeholdskostnadene lavest?',
    options: [
      { key: 'A', text: 'Hvis reder har ansvaret' },
      { key: 'B', text: 'Hvis leietaker har ansvaret' } ] },
  ov6_ulykke_faktorer: { type: 'text',
    question: 'Hvilke faktorer påvirker hvem som burde bære kostnadene ved ulykker?',
    placeholder: 'Skriv én faktor …' },
  ov6_kollisjon_ansvar: { type: 'poll',
    question: 'Hvem burde være ansvarlig ved kollisjoner?',
    options: [
      { key: 'A', text: 'Reder' },
      { key: 'B', text: 'Leietaker' } ] },
  ov6_reder_ansvar: { type: 'text',
    question: 'Noen ulykker som reder burde være ansvarlig for?',
    placeholder: 'Skriv ett eksempel …' },
  // ===== Eksamensøving 7 — M&A (oppkjøp av teknologibedrift; diskuteres denne uken) =====
  // Hints-only discussion deck: NO `correct` on any poll — the class classifies the five
  // risks live under the two lenses (asymmetrisk info / minstekostnadsprinsippet); the
  // worked answer lives in the gated oving7_solution.html. The three multi polls reuse the
  // same five risk labels on purpose — comparing "who should be liable?" with "who knows
  // more?" and "who can control it?" IS the pedagogical point.
  ov7_risikoer: { type: 'poll', multi: true,
    question: 'Hvilke av risikoene bør selgerne ta erstatningsansvar for?',
    options: [
      { key: 'A', text: 'Rettstvister om patentkrav' },
      { key: 'B', text: 'Nedgang i etterspørselen' },
      { key: 'C', text: 'Vanskelig kulturforening' },
      { key: 'D', text: 'Fremtidige skattekrav' },
      { key: 'E', text: 'Nye EU-regler' } ] },
  ov7_teori: { type: 'text',
    question: 'Hvilken økonomisk teori kan vi bruke?',
    placeholder: 'Skriv din idé …' },
  ov7_asymmetri: { type: 'poll', multi: true,
    question: 'For hvilke av risikoene vet selger mer enn kjøper?',
    options: [
      { key: 'A', text: 'Rettstvister om patentkrav' },
      { key: 'B', text: 'Nedgang i etterspørselen' },
      { key: 'C', text: 'Vanskelig kulturforening' },
      { key: 'D', text: 'Fremtidige skattekrav' },
      { key: 'E', text: 'Nye EU-regler' } ] },
  ov7_kontroll: { type: 'poll', multi: true,
    question: 'Hvilke av risikoene kan kjøper selv påvirke etter oppkjøpet?',
    options: [
      { key: 'A', text: 'Rettstvister om patentkrav' },
      { key: 'B', text: 'Nedgang i etterspørselen' },
      { key: 'C', text: 'Vanskelig kulturforening' },
      { key: 'D', text: 'Fremtidige skattekrav' },
      { key: 'E', text: 'Nye EU-regler' } ] },
  // ===== Eksamensøving 8 — Diamanter (omdømme og relasjonskontrakter) =====
  // Open prompts that scaffold the answer; no `correct` — the class finds the two
  // mekanismer (omdømme, relasjonskontrakter) and maps each kjennetegn live.
  ov8_teori: { type: 'text',
    question: 'Hvilken økonomisk teori kan vi bruke for å forklare handel uten kontrakter?',
    placeholder: 'Skriv din idé …' },
  ov8_plakater: { type: 'text',
    question: 'Hvordan kan plakatene av medlemmer som ikke etterlever voldgiftsavgjørelser lette handel?',
    placeholder: 'Skriv ett argument …' },
  ov8_etnisk: { type: 'text',
    question: 'Hvordan kan det at handelen domineres av én etnisk gruppe lette handel?',
    placeholder: 'Skriv ett argument …' },
  ov8_meglere: { type: 'text',
    question: 'Hvordan kan bruk av mellommenn (meglere) lette handel?',
    placeholder: 'Skriv ett argument …' },
  ov8_nettverk: { type: 'text',
    question: 'Hvorfor er en forhandlers nettverk en av de viktigste faktorene for suksess?',
    placeholder: 'Skriv ett argument …' },
  // ===== Eksamensøving 9 — Skjult eierskap (Panama Papers / DNB) =====
  // Three open ask-the-room prompts → text brainstorm (no `correct`; the class
  // generates the tiltak live, the worked answer lives in the gated solution deck).
  ov9_teori: { type: 'text',
    question: 'Hvordan kan myndighetene utnytte behovet for tillit til å svekke eller bryte ned slike systemer?',
    placeholder: 'Skriv ditt svar …' },
  ov9_svekk_angi: { type: 'text',
    question: 'Hvordan kan myndighetene gjøre det mer fristende å angi den andre?',
    placeholder: 'Skriv ett tiltak …' },
  ov9_svekk_omdomme: { type: 'text',
    question: 'Hvordan kan myndighetene svekke omdømme-mekanismen som holder systemet sammen?',
    placeholder: 'Skriv ett tiltak …' },
  ov9_svekk_relasjon: { type: 'text',
    question: 'Hvordan kan myndighetene svekke de langsiktige relasjonene i systemet?',
    placeholder: 'Skriv ett tiltak …' },
  ov9_beloenning: { type: 'poll',
    question: 'Unndrageren får beholde det unndratte og en belønning – mot å gi bevis mot tilretteleggeren. God eller dårlig idé?',
    options: [{ key: 'A', text: 'God idé' }, { key: 'B', text: 'Dårlig idé' }] },
  // ===== Eksamensøving 10 — Patenttroll (sivilprosess; eksempelsvar løsningsuka) =====
  // Diskusjonspoller — ingen `correct`: klassen resonnerer, dekket stopper før svaret.
  ov10_ignorere: { type: 'text',
    question: 'Under hvilke forutsetninger kan TechNor trygt ignorere trusselen om søksmål?',
    placeholder: 'Skriv din idé …' },
  ov10_omdomme: { type: 'poll',
    question: 'Spiller det en rolle om IP Holdings har gjort søksmålsvarselet offentlig?',
    options: [{ key: 'A', text: 'Ja' }, { key: 'B', text: 'Nei' }] },
  ov10_forlik_faktorer: { type: 'text',
    question: 'Hvilke faktorer avgjør størrelsen på forliksbeløpet TechNor kan forhandle seg fram til?',
    placeholder: 'Skriv én faktor …' },
  ov10_norge: { type: 'text',
    question: 'Hvorfor er patenttroll mindre utbredt i Norge enn i USA?',
    placeholder: 'Skriv ett argument …' },
  // ===== Eksamensøving 10 — Meglerhonorar =====
  // One free-text poll per oppgave (MST ps3 hints pattern). No `correct` marked on
  // either: the model that "wins" (progressiv provisjon) and the ban's rationale are
  // the answers, so the discussion deck must not telegraph them — hints only, students
  // find them in the gated solution deck.
  // Oppgave (a): a problem-board — one column per honorarmodell, students write in the
  // problem(s) with each. multi:true → several entries per person, no vote tally.
  ov11_problemer: { type: 'choicetext', multi: true,
    question: 'Hva er problemet med hver honorarmodell?',
    desc: 'Velg en modell, skriv ett problem og send – gjerne flere på flere modeller.',
    options: [
      { key: 'A', text: 'Fastpris' },
      { key: 'B', text: 'Timepris' },
      { key: 'C', text: 'Flat provisjon' },
      { key: 'D', text: 'Progressiv provisjon' } ],
    placeholder: 'Skriv ett problem …',
    pickHint: 'Velg en modell, skriv problemet og trykk Send.',
    moreHint: 'Sendt! Du kan legge til flere – på flere modeller.' },
  // Oppgave (b): open free-text — collect candidate rationales for the ban.
  ov12_grunner: { type: 'text',
    question: 'Hva kan være grunner til at progressiv provisjon er forbudt?',
    placeholder: 'Skriv ditt svar …' },
}
