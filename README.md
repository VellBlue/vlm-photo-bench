# How you word the question matters more than model size

A benchmark for vision-language models on real photography: 133 hand-annotated
photographs, ten questions, 1330 human judgements.

**[Read the article](https://VellBlue.github.io/vlm-photo-bench/)** · **[Leggilo in italiano](https://VellBlue.github.io/vlm-photo-bench/it/)**

## The finding

Rewriting one question, without touching a single weight, was worth 35 points.
That is more than the gap between a 4-billion and an 8-billion model. So this is
not a leaderboard: it is a measurement of how much a score is measuring you
rather than the model.

## What is here

- `data/verita.json`: the ground truth, annotated by hand one photograph at a time
- `data/vocabolario.json`: the ten questions, each with the reason it is worded that way
- `data/*.sqlite3`: every answer the models gave, including the unreadable ones
- `code/`: the querying protocol and the script for each individual test

File names are in Italian, and so are the ten questions. That is the language
they were written in, and section 8 of the article measures what changes when
they are translated.

## What is not here, and why

**The photographs.** They are mine, there are people in them, and they do not go
into the package. The consequence has to be stated: **the measurement is not
reproducible to the letter.** Anyone who wants to redo it has to use their own
archive. The method is written so that this is possible: the questions, the
protocol, the way of annotating and the comparison against the parrot are all
here.

Photograph identifiers (`c01`, `c02`…) and shoot identifiers (`s01`, `s02`…) are
deliberately neutral.

## Redoing it on your own archive

```bash
ollama pull qwen3-vl:4b
python3 code/banco.py qwen3-vl:4b
```

## Licence

Data and code: CC BY 4.0. The photographs are not included.

Measured on a MacBook Air M4 (16 GB) and a MacBook Pro M5 Pro (24 GB).
Entirely local: no cloud, no paid API.
