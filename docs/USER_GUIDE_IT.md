# Meridian — Guida utente (Italiano)

Meridian è un assistente per decisioni di investimento locale, che gira sul tuo Mac. Non
fa mai trading al posto tuo: ti aiuta a capire cosa possiedi e ti suggerisce cosa valutare
di fare, con piena trasparenza su da dove viene ogni numero.

_English: see `docs/USER_GUIDE_EN.md`._

## 1. Per iniziare

1. Avvia l'app: `bash scripts/start.sh` dalla cartella del progetto. Stampa un URL
   locale (`http://127.0.0.1:5173`) e, se il tuo iPhone è sulla stessa rete Wi-Fi, un URL
   di rete locale da aprire sul telefono (vedi `docs/IPHONE_ACCESS.md`).
2. Al primo avvio, Meridian gira in **modalità DEMO**: un portafoglio di esempio con dati
   simulati, sempre etichettato chiaramente **DEMO** ovunque appaia, così puoi esplorare
   ogni schermata senza inserire dati reali o una chiave API.
3. Quando sei pronto a usare i tuoi dati, vai in **Impostazioni** e completa la
   **procedura guidata** (profilo finanziario + obiettivi), oppure vai direttamente in
   **Portafoglio** per crearne uno reale.

## 2. Procedura guidata (il tuo profilo finanziario)

La procedura guidata (5 passi: dati di base, rete di sicurezza, capitale e obiettivi,
profilo di rischio, riepilogo) è facoltativa ma consigliata — alimenta:

- La classificazione di rischio **volontà / capacità / necessario** mostrata nel
  riepilogo, ciascuna con una spiegazione in linguaggio semplice.
- Il **tetto massimo di posizione** usato dal motore decisionale quando suggerisce
  quanto comprare (un tetto più stretto se il tuo livello di rischio necessario è basso).
- Il **contributo mensile** usato per dimensionare i suggerimenti "compra
  gradualmente".
- La **proiezione di distanza dagli obiettivi** in Portafoglio → Analisi.

Niente qui viene valutato: le incoerenze (es. "alta tolleranza al rischio ma nessun
fondo di emergenza") vengono segnalate come osservazioni in linguaggio semplice, non
come penalità.

## 3. Costruire un portafoglio

Vai in **Portafoglio → Nuovo portafoglio**, poi aggiungi uno o più **conti** (solo
un'etichetta — Meridian non si collega mai a un broker reale). Aggiungi posizioni e
transazioni in tre modi:

- **Inserimento manuale di una posizione**: quantità, costo medio, facoltativamente un
  ticker o ISIN.
- **Registra una transazione**: acquisto/vendita/dividendo/commissione/deposito/prelievo
  — è il registro autorevole; posizioni e saldi di liquidità vengono derivati da qui.
- **Importazione CSV**: scarica il modello, mappa le colonne dell'esportazione del tuo
  broker, verifica un'anteprima (ogni riga mostra accettata/rifiutata con un motivo),
  poi conferma.

Un ticker (es. `AAPL`) è ciò che permette a Meridian di cercare un prezzo reale per una
posizione. Senza, la posizione resta comunque tracciata al costo, etichettata onestamente
come "non calcolabile" per il valore di mercato, mai indovinata.

## 4. Mercati

**Mercati** permette di cercare qualsiasi strumento e vederne l'ultima quotazione, un
grafico dello storico prezzi e un **pannello di provenienza**: quale fornitore l'ha
fornita, quanto è aggiornata (in tempo reale / ritardata / fine giornata / cache / DEMO
/ simulata) e un punteggio di qualità. Ogni prezzo, ovunque nell'app, porta con sé questa
stessa informazione.

## 5. Portafoglio → Decisioni

Clicca **"Analizza il mio portafoglio"** nella pagina del tuo portafoglio. Meridian
esegue i suoi modelli quantitativi deterministici sulle posizioni attuali (vengono
analizzate solo azioni/ETF con un ticker) e produce una scheda decisione per ogni
posizione:

- **In breve**: azione (Compra / Compra gradualmente / Mantieni / Riduci / Vendi / Evita
  di aggiungere / Attendi), confidenza, orizzonte, data di revisione e un importo
  indicativo (se il tuo profilo ha dati sufficienti per calcolarne uno).
- **Perché**: una frase in linguaggio semplice — la ragione più forte dietro l'azione.
- **Analisi completa**: ogni elemento a favore e contrario, i rischi principali, cosa
  farebbe cambiare la view, le assunzioni usate e la scomposizione esatta della
  confidenza (complessiva / qualità dei dati / accordo tra modelli / adeguatezza al
  portafoglio).

Niente qui è una previsione. Una decisione basata su dati DEMO o non aggiornati è sempre
marcata come tale e non suggerisce mai di investire nuovo capitale — da dati non
verificati vengono prodotte solo azioni prudenti (Mantieni, Attendi, Riduci, Vendi,
Evita). Puoi **ignorare** una decisione o **rimandarla** di 7 o 30 giorni; rianalizzare
crea sempre un nuovo set di decisioni (quelle precedenti vengono conservate, non
cancellate, per riferimento futuro).

## 6. Portafoglio → Analisi

Metriche reali e calcolate sull'intero portafoglio: performance dall'inizio (un
rendimento ponderato per capitale, XIRR), metriche di rischio (volatilità, Sharpe,
Sortino, Calmar, drawdown massimo, VaR storico/Expected Shortfall), concentrazione
(peso delle prime 3 posizioni, HHI), cluster di correlazione e distanza da ciascun
obiettivo (una proiezione sotto un'assunzione fissa e dichiarata chiaramente — mai una
previsione). Tutto ciò che non può ancora essere calcolato (es. non abbastanza posizioni
con storico prezzi) lo dichiara apertamente, con il motivo.

## 7. Home

La tua dashboard: valore totale, liquidità, attività recente, le tue decisioni
principali per confidenza, eventuali segnali di rischio (es. un avviso di
concentrazione), un riepilogo della freschezza dei dati e le barre di avanzamento degli
obiettivi.

## 8. Impara

Ogni termine tecnico usato nell'app — rendimento, volatilità, drawdown, Sharpe, Sortino,
RSI, MACD, ATR, VaR, Expected Shortfall, diversificazione, correlazione, concentrazione,
momentum, media mobile, XIRR, confidenza, freschezza e altri ancora — ha qui una voce
pensata per principianti: cosa significa, perché è importante, il suo limite e un
esempio pratico. Le stesse spiegazioni compaiono come tooltip ovunque il termine sia
usato altrove nell'app.

## 9. Impostazioni

Lingua (italiano/inglese), valuta di base, tema, Modalità a Basse Risorse, modalità
DEMO, e **Fornitori**: inserisci una tua chiave API gratuita Alpha Vantage per
sostituire i dati DEMO/in cache con quotazioni reali (ottienine una su
https://www.alphavantage.co/support/#api-key), controlla l'utilizzo della quota, testa
la connessione e gestisci la cache locale dei prezzi.

## 10. Dati, privacy e onestà

- Tutti i dati risiedono in `data/local/meridian.db` sul tuo Mac — nulla viene caricato
  altrove.
- Nessuna credenziale broker viene mai richiesta o memorizzata.
- Ogni numero è tracciabile: fatto osservato, metrica calcolata, stima statistica,
  output di un modello o assunzione — l'interfaccia indica sempre di quale si tratta, e
  i dati DEMO/simulati sono sempre etichettati in modo visibile.
- La confidenza non sale mai quando la qualità dei dati sottostanti scende — è un
  invariante testato, non solo un'intenzione di design.

## 11. Limiti

Vedi `docs/LIMITATIONS.md` per l'elenco completo ed esplicito di ciò che v0.1 non fa
(niente trading live, niente automazione con i broker, niente LLM, niente watchlist e
altro) e delle semplificazioni note in ciò che calcola.
