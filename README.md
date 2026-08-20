# Conta più come scrivi la domanda che quanto è grande il modello

Un banco di prova per modelli visione-linguaggio su fotografia vera: 133
fotografie annotate a mano, dieci domande, 1330 giudizi umani.

**[Read the article](https://VellBlue.github.io/vlm-photo-bench/)** · **[Leggilo in italiano](https://VellBlue.github.io/vlm-photo-bench/it/)**

## Cosa c'è qui

- `dati/verita.json` — la verità di riferimento, annotata a mano una foto per volta
- `dati/vocabolario.json` — le dieci domande, con scritto perché ognuna è formulata così
- `dati/*.sqlite3` — tutte le risposte dei modelli, comprese quelle illeggibili
- `codice/` — il protocollo di interrogazione e gli script delle singole prove

## Cosa non c'è, e perché

**Le fotografie.** Sono mie, ci sono persone dentro, e non entrano nel
pacchetto. La conseguenza va detta: **la misura non è riproducibile alla
lettera** — chi vuole rifarla deve usare il proprio archivio. Il metodo è
scritto perché sia possibile: le domande, il protocollo, il modo di annotare e
il confronto col pappagallo sono tutti qui.

Gli identificativi delle fotografie (`c01`, `c02`…) e dei servizi (`s01`,
`s02`…) sono neutri di proposito.

## Come rifarla sul proprio archivio

```bash
ollama pull qwen3-vl:4b
python3 codice/banco.py qwen3-vl:4b
```

Le domande sono in italiano ed è una scelta, non una dimenticanza: la sezione 8
misura quanto cambia traducendole.

## Licenza

Dati e codice: CC BY 4.0. Le fotografie non sono incluse.

Misurato su un MacBook Air M4 (16 GB) e un MacBook Pro M5 Pro (24 GB).
Interamente in locale: niente cloud, niente API a pagamento.
