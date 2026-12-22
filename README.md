# Breakthrough — unapređenje 1

U VS Code otvori raspakovani folder u kojem je arena.py. Izaberi Terminal → New Terminal. Potreban je Python 3.10+ sa Tkinterom. Nema dodatnih paketa. Na Windowsu možeš koristiti py umjesto python.

## Prvo provjeri vrijeme
```
python provjera.py
python provjera_gui.py
python test_vremena.py
python gui.py
```
Test vremena tri puta pokreće agenta i svaki put provjerava tri poteza. Prvi uključuje pokretanje procesa. Ako izmjeri 4 s ili više, prijavljuje grešku. To je upozorenje prije zvaničnog roka od 5 s. Nijedan test ne garantuje da sistem nikada neće zastati.

Glavni nas_agent.py koristi engine_v2.py i planira do 2,5 s, uz najviše 14 redovnih polupoteza. Sat se provjerava na svakom čvoru. d=5/6 znači da je završio 5, a pokušao 6. Ako ga sat prekine, koristi posljednju završenu dubinu ili legalan rezervni potez. GUI mjeri do prijema odgovora u čitaču. Originalni engine.py je potreban za pravila u GUI-ju i areni. original_agent.py poziva original sa 2,5 s za poređenje.

## Trening
Za kratku probu pokreni jednu komandu.
```
python arena.py --train 1 --pairs 1 --seconds 0.03
```
Za veći trening pokreni sljedeću komandu.
```
python arena.py --train 5 --pairs 5 --seconds 0.10
```
Program sam bira tri vrijednosti koje mijenja za −30% ili +35%. Kandidat igra po dvije partije za svako otvaranje, jednom kao bijeli i jednom kao crni. Zamjenjuje prethodnog samo ako pobijedi u više od pola partija. Na kraju igra dodatnu kontrolu protiv osnovne verzije. Kontrola samo prikazuje rezultat. Loš rezultat ne briše kandidata.

Svaki novi trening kreće od osnovnih težina i upisuje kandidat.json poslije svakog kruga. Sačuvaj kopiju prethodnog ako ti je važan. {} znači da nisu prihvaćene promjene. Za nastavak od ranijeg rezultata sa novim otvaranjima koristi
```
python arena.py --train 5 --pairs 5 --seconds 0.10 --weights kandidat.json --start 20000 --seed 23
```

## Provjera kandidata
```
python arena.py --compare --pairs 10 --seconds 0.20 --start 30000
```
Prvi broj u razlomku je broj pobjeda kandidata. Za provjeru pri vremenu za igru koristi --seconds 2.5 i druge početne pozicije, npr. --start 40000. Test može potrajati. Arena mjeri poziv choose, a test_vremena.py uključuje i komunikaciju. Trening uvijek radi odvojeno od takmičarskih partija.

U prozoru igre izaberi protivnika „agent“ i fajl trenirani_agent.py poslije treninga. Pokreni novu partiju da se težine ponovo učitaju. Glavni agent ostaje isti. Ako želiš zadržati rezultat, sačuvaj i kandidat.json uz trenirani_agent.py. Za osnovnog agenta taj JSON nije potreban.
