# Breakthrough – Unapređenje 2

Raspakuj u novi folder. Pokreni `python gui.py`. Za igru bez treninga koristi se nas_agent.py i engine_v2.py. GUI koristi i engine.py i most.py. Nema dodatnih paketa. Potrebni su Python 3.10+ i Tkinter.

## Šta se promijenilo

- MOVE_SECONDS u engine_v2.py je 3,5 s. Rok sudije ostaje 5 s. Provjera sata na svakom čvoru prekida pretragu, a agent vraća potez sa završene dubine ili legalnu rezervu. Operativni sistem i pokretanje procesa mogu produžiti ukupno vrijeme.
- Ako postoji samo jedna odbrana od neposrednog izlaska protivnika na cilj, agent je igra odmah nakon provjere sopstvene pobjede.
- Agent traži izlazak na pretposljednji red izvan dometa protivničkih pješaka. Prvo provjerava da protivnik ne može ranije stići na cilj. Posljednja dva reda u smjeru napada ne mogu se blokirati barikadom. U ovoj igri dozvoljeno je i dijagonalno kretanje na prazno polje.
- Evaluacija dodaje 2 poena po različitom dostupnom polju naprijed. Kada ostane do 12 pješaka ukupno, dodaje 18 za svakog pješaka dva koraka od cilja. To su probne vrijednosti.
- Podrazumijevani trening radi u jednom procesu. Prikazuje potez približno svake tri sekunde, rezultat svake partije i procjenu vremena za preostale partije u seriji. Ctrl+C prekida trening. Poslije svakog završenog kruga čuva kandidat.json. Glavni agent ga ne učitava. Za trenirani_agent.py potreban je fajl iz treninga. Prije novog treninga sačuvaj svoj raniji kandidat.json ako ga želiš zadržati.

## Provjere

- `python provjera.py` provjerava legalnost, odbranu, prekid i komunikaciju.
- `python provjera_gui.py` provjerava rok bez otvaranja prozora.
- `python provjera_proboja.py` provjerava sve odgovore na otkrivene proboje u uzorku od 200 nasumičnih partija.
- `python test_vremena.py` testira devet poziva kroz most. Upozorenje na 4 s je strože od pravila igre.
- `python arena.py --previous --pairs 8 --seconds 0.04 --workers 3` ponavlja brzi meč s prethodnom verzijom iz prethodni.py. Vrijeme je isto za obje strane. Za stabilnije mjerenje izostavi --workers 3.
- `python arena.py --train 1 --pairs 1 --seconds 0.08` je kratka provjera treninga.

U rezultatima su mjerenja iz razvojnog okruženja. U kratkim partijama sat i opterećenje utiču na ishod. Prednost na punih 3,5 s nije utvrđena. Za zasebno poređenje su samo u eksperimentu probane i 3,8 s. Verzija za igru zadržava 3,5 s.
