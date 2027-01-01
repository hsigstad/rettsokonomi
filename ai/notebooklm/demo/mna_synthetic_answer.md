# Eksamensøving 6 (M&A) — syntetisk studentsvar for Gemini Notebook-tilbakemeldingsdemoen

Dette er et **bevisst middelmådig** svar, skrevet for en demonstrasjon i forelesning
av Gemini Notebook-tilbakemeldingsarbeidsflyten. Lim "STUDENTSVAR"-blokken under inn i
tilbakemeldingsnotatboken og be om tilbakemelding; de bevisste svakhetene (listet
nederst) er det tilbakemeldingen bør fange opp.

## Slik kjører du demoen

1. Åpne kursets **Tilbakemelding**-notatbok (kilder: `feedback_guide.md`,
   `foundations_toolkit.md`, M&A-oppgaven `mna.org`; eventuelt en «Hva et godt svar
   inneholder»-boks).
2. Lim STUDENTSVAR-blokken under inn i chatten og spør:
   *«Gi tilbakemelding på dette svaret på Eksamensøving 6 (M&A).»*
3. Les den strukturerte tilbakemeldingen (fem kriterier, Sterk/Middels/Svak) høyt,
   og gå så til oppsummeringsslidene i demodekket (`mna_feedback_demo.html`).

---

## STUDENTSVAR (lim inn dette)

**Eksamensøving 6 — M&A**

Eierne av Norsk Teknologi AS skal selge selskapet til GlobalTech Inc., og GlobalTech
vil ha en klausul om garantier og erstatningsansvar for en rekke risikoer. Mitt råd
til eierne er at de bør være forsiktige med å påta seg for mye erstatningsansvar,
fordi det er selgerne som ender opp med å betale regningen hvis noe går galt etter
salget.

Hvis selgerne går med på garantier for alle de fem risikoene, tar de på seg en stor
og usikker forpliktelse. Det kan bli veldig dyrt for dem, for eksempel hvis det
kommer et stort skattekrav eller en patenttvist. Derfor bør de helst prøve å begrense
ansvaret sitt mest mulig, slik at de sitter igjen med en trygg og forutsigbar sum fra
salget. Garantier gjør også at kjøperen føler seg tryggere og får mer tillit til
avtalen, noe som er bra for forhandlingen.

Når det gjelder de ulike risikoene, mener jeg at selgerne bør ta ansvar for de
risikoene som henger sammen med selskapet slik det er i dag, siden det var de som
bygde opp selskapet og vet mest om hvordan det har blitt drevet. Det gjelder blant
annet kulturen i selskapet (risiko 3) og hvordan teknologien er utviklet (risiko 5),
fordi dette er noe selgerne har skapt. Det ville være urettferdig om kjøperen skulle
sitte igjen med problemer som egentlig stammer fra selgernes tid.

Når det gjelder nedgang i etterspørselen (risiko 2), er dette noe ingen egentlig kan
styre, og derfor er det vanskelig å si hvem som bør ha ansvaret. Markedet svinger, og
det er uansett vanskelig å forutse. Skattekrav (risiko 4) og patenttvister (risiko 1)
er alvorlige, men også her bør selgerne prøve å forhandle seg bort fra ansvaret,
fordi slike krav kan bli svært store.

Alt i alt vil jeg råde selgerne til å ta på seg minst mulig erstatningsansvar for å
beskytte seg selv. Hvis de likevel må gi noen garantier, bør de be om en høyere pris
for selskapet som kompensasjon. På den måten reduserer de risikoen sin og sikrer et
godt salg.

---

## Bevisste svakheter (fasit til foreleser — lim IKKE dette inn)

Koblet til de fem vurderingskriteriene og diagnosetaggene i `feedback_guide.md`:

| # | Hvor | Den plantede svakheten | Kriterium / tagg |
|---|------|------------------------|------------------|
| 1 | Hele svaret | Navngir **ingen** økonomisk teori — ingen asymmetrisk informasjon, nytte-kostnadsanalyse eller minstekostnadsprinsipp. Resonnerer i «rettferdig / trygt / dyrt». | Valg av teori (Svak) / `rammeverk-mangler` |
| 2 | Avsnitt 3 | **Får risikofordelingen bakvendt.** Legger risiko 3 (kultur) og 5 (EU/teknologi) på *selger* fordi «de skapte det» — men etter salget er det *kjøper* som kontrollerer integrasjon og tilpasning. Å legge ansvaret på selger dreper kjøpers insentiv til å redusere disse risikoene. | Anvendelse (Svak) / `rammeverk-feilanvendt` |
| 3 | Avsnitt 4 | Rådgir selger til å **forhandle seg bort fra** ansvar for skattekrav (4) og patenttvister (1) — nettopp risikoene der selger vet mest. Dette er den sentrale asymmetrisk-informasjon-logikken snudd på hodet (garantier her lar selger troverdig avsløre privat informasjon → kjøper slutter å diskontere → høyere pris). | Svar på spørsmålet / Anvendelse (Svak) / `rammeverk-feilanvendt` |
| 4 | Avsnitt 2 | «Garantier gjør at kjøperen føler seg tryggere og får mer tillit» — oppgir **effekten uten mekanismen**. Ingen forklaring av hvorfor (ingen kobling til at kjøper ellers diskonterer verdien under asymmetrisk informasjon). | Anvendelse / `mekanisme-uklar` |
| 5 | Risiko 2 | **Svarer ikke** på hvem som bør bære etterspørselsrisikoen — punter med «vanskelig å si». Spørsmålet ber eksplisitt om en anbefaling per risiko. | Svar på spørsmålet / `spørsmål-ikke-besvart` |
| 6 | Hele svaret | **Ingen talleksempel.** Rent generisk («kan bli svært store», «markedet svinger»); kobler ikke resonnementet til konkrete beløp slik et godt svar gjør. | Kobling til casen / `case-ikke-koblet` |
| 7 | Siste avsnitt | Konklusjonen «ta på seg minst mulig ansvar for å beskytte seg selv» hviler på en **uuttalt forutsetning** om at mindre ansvar alltid gjør selger bedre stilt — ignorerer at prisen justeres ned tilsvarende, så effektiv risikofordeling er en Pareto-forbedring, ikke et nullsumspill. | Forutsetninger og robusthet / `forutsetning-uuttalt` |

Ekte styrker (så svaret leses som *middelmådig*, ikke strykende) — gode «det som fungerte»-sitater:
- Fornemmer at selger «vet mest om hvordan det har blitt drevet» — streifer asymmetrisk informasjon uten å navngi den.
- Riktig instinkt om at risiko bør kobles til hvem som er knyttet til / kan påvirke hver risiko (men anvendt bakvendt).
- Ser til slutt at prisen kan kompensere for garantier — kimen til Pareto-poenget, men uutviklet.
- Går konkret gjennom alle fem navngitte risikoene og partene i casen.

Forventede ratinger (grovt): Svar på spørsmålet **Middels**, Valg av teori **Svak**,
Anvendelse **Svak**, Kobling til casen **Middels/Svak**, Forutsetninger **Svak**.
