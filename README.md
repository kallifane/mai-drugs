# mai-drugs

Skill `mai-drugs`: gestisce le richieste di farmaci al medico di base. Calcola quando finiscono le scorte e invia da sola la richiesta di ricetta al medico (email, SMS o WhatsApp) qualche giorno lavorativo prima; tiene traccia delle scorte dai ritiri.

Il repo è la skill: `SKILL.md` sta nella radice.

## Uso

Si parla in chat, senza comandi:

- "Mi restano 12 compresse di X" → calcola fine scorta e data di invio, e programma la richiesta al medico
- "Devo chiedere la ricetta adesso" → invia subito la richiesta al medico
- "Ho ritirato 2 scatole di X" → aggiorna le scorte, ricalcola fine scorta e data di invio
- "Quando finiscono le medicine?" → risposta in una riga
- Avvio senza testo (o solo col nome della skill) → controllo automatico, lanciato dal controllo periodico dell'agente (es. una volta al giorno): invia le richieste arrivate alla data di invio e avvisa se qualcosa non va. Se l'agente non sa programmare un invio a una data precisa, basta questo controllo
- "Fai una prova adesso" → in modalità test, invia subito la richiesta al tuo indirizzo di prova
- "Passa in modalità reale" / "Torna in modalità test" → cambia modalità

Date e scorte le calcola `calcola.py` (solo Python standard), che legge la data dall'orologio di sistema e salta weekend e festività italiane. Al ritiro la skill aggiorna subito le scorte: se non dici quante unità restano, le stima dall'ultimo conteggio e te lo segnala.

Una sola email per i farmaci vicini: le richieste con data di invio uguale o distante al massimo un giorno lavorativo partono insieme, alla data più vicina. Nessun farmaco viene ritardato per aspettarne un altro.

Modalità test (predefinita): tutto funziona come per davvero (calcoli, programmazione, controlli, verifica dell'invio, avvisi), ma i messaggi destinati al medico arrivano al tuo indirizzo di prova, con `[TEST]` nell'oggetto e l'indicazione del destinatario reale. Si passa al medico solo quando lo chiedi tu, dopo aver confermato il suo indirizzo; gli invii già programmati vengono riprogrammati verso di lui.

Rete di sicurezza: prima di programmare l'invio la skill verifica che il canale funzioni (login valido), lo ricontrolla il giorno prima, dopo l'invio verifica che il messaggio sia davvero partito e, se qualcosa fallisce, avvisa su un canale diverso da quello del medico. Al momento della programmazione crea anche promemoria (es. calendario) che scattano da soli anche se l'agente non gira: se l'invio va a buon fine vengono chiusi, altrimenti sono l'allarme.

Alla prima volta la skill chiede lingua, tono, medico, canale e recapito, anticipo dell'invio, farmaci e canale per gli avvisi. Profilo e scorte vengono salvati in `dati/`, che git ignora: i dati personali non finiscono nel repo.

## Backlog

- [ ] Installazione da Hermes: verificare formato skill e struttura di repo attesi, e che il percorso `dati/` funzioni anche lì.
- [ ] Struttura plugin (`plugin.json`, catalogo) se si vuole il marketplace.
- [ ] Nome e autore da definire.
- [ ] Licenza.
