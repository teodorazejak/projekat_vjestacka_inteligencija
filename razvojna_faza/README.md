# Suhozid • Breakthrough V3

## Igra na Windowsu

Raspakuj ZIP u novi folder i pokreni **POKRENI.bat** ili u tom folderu otvori terminal i pokreni `python gui.py`. Potrebni su Python 3.10 ili noviji i Tkinter. Nema dodatnih paketa. V2 ostaje u svom folderu.

1. Za našeg agenta izaberi **crni** ako igraš kao u snimljenim partijama.
2. Za ručni unos protivnikovih poteza izaberi **čovjek**. Za automatski meč izaberi **agent** i kao fajl protivnika odaberi `agent_v2.py`. Ako je u oba polja isti agent, V3 igra sama protiv sebe.
3. Klikni **Nova partija**. Budžet za pretragu je 3,5 s. GUI ima rok od 5 s u automatskom meču. Brza odluka je moguća pri direktnoj pobjedi, proboju ili jedinoj odbrani.
4. Za upotrebu našeg agenta izvan ovog GUI-ja drži `nas_agent.py`, `engine_v3.py` i `aktivne.json` u istom folderu. Bez JSON fajla koriste se osnovne težine V3.

## Trening jednim klikom

Pokreni **TRENING.bat** ili `python treniraj.py`. Nemoj istovremeno igrati takmičarsku partiju ili pokretati drugi trening. Trening opterećuje procesor. Prve procjene trajanja su grube.

- Podrazumijevano se koriste najviše tri paralelna procesa. Parametar `--workers 2` smanjuje opterećenje. Na računaru sa dovoljno jezgara probaj `python treniraj.py --workers 6`.
- Kreće se od trenutno aktivnih težina. U svakom od 12 krugova mijenjaju se tri koeficijenta i igra se pet otvaranja u obje boje po 0,15 s. Kandidat prolazi sa najmanje 6/10. Nasumična otvaranja imaju 4–8 legalnih poteza.
- Ako je bilo izmjena, slijedi dodatnih 30 partija na novim otvaranjima po 0,35 s protiv verzije aktivne na početku. Tek sa najmanje 19/30 ukupno i najmanje 8/15 u svakoj boji program mijenja `aktivne.json`. Ovo je praktičan prag za izbor kandidata. Rezultat zavisi od računara i ne garantuje prednost na punom vremenu.
- Po završetku pokreni novu partiju. Nema ručnog prebacivanja koda. U folderu `treninzi` svaki pokušaj ima poseban podfolder sa izvještajem, prethodnim i kandidatskim težinama. Za povratak kopiraj sadržaj odgovarajućeg `prije.json` u `aktivne.json`. Prazan objekat `{}` vraća osnovni V3.
- Prekid sa Ctrl+C može sačekati da se završe pokrenute partije. Završeni krugovi ostaju sačuvani. Za kraći pokušaj koristi `python treniraj.py --train 3`. Kontrola i dalje obuhvata 30 partija ako se težine promijene.

Trening podešava evaluaciju kroz međusobne partije. Video i istorije partija se ne koriste za automatsko učenje. Pretraga, pravila i maksimalno vrijeme ostaju isti.

## Kako pregledati poraz

U folderu `partije` GUI čuva jedan JSON po partiji i ažurira ga poslije svakog poteza, uključujući poništavanje unosa. Komanda `python pregled.py` provjerava i prikazuje posljednju partiju. Za stariju pokreni `python pregled.py partije/IME_FAJLA.json`.

Ocjena se čita iz ugla igrača koji je birao potez. Prazne vrijednosti su očekivane za ljudske poteze, brze odluke i protivnike koji ne daju statistiku. Ako je partija završena zbog greške ili vremena, pogledaj i polje `razlog`. Za analizu poraza dovoljan je taj JSON.

## Izmjene u pretrazi

- Procjena zaštite polja izuzima pješaka koji se pomjera.
- Procjena proboja koristi dostupne putanje, napadnuta polja, broj mogućih presretača i preostale barikade. To je približna procjena. Direktan proboj provjerava se zasebno.
- Preventivne barikade na putu protivnika tri koraka od cilja imaju viši prioritet i izuzete su iz preskakanja kasnih barikada. Raniji filter samo za dva koraka gledao je red na kojem su barikade zabranjene.
- Od 18 preostalih pješaka postepeno raste težina završnice. Vrijednost čuvanja neiskorišćene barikade opada.
- Quiescence pretraga na granici dubine provjerava i odbranu od sigurnog proboja, odabrana uzimanja i ponovna uzimanja. Dodatni budžet od dva polupoteza ograničava trošak. Obavezna odbrana od direktne pobjede provjerava se i dalje.
- Novi parametri za trening su `race`, `finish`, `wall_pressure` i `mobility`.

## Provjere i dodatni eksperimenti

Pokreni komande iz raspakovanog foldera.

```
python provjera.py
python provjera_gui.py
python provjera_proboja.py
python provjera_v3.py
python test_vremena.py
```

Za nezavisno poređenje aktivnih težina sa V2 koristi `python arena.py --previous --weights aktivne.json --pairs 10 --seconds 0.5 --workers 3 --start 330000`. Za osnovni V3 izostavi `--weights aktivne.json`. Zadrži iste uslove za oba agenta. Arena prekida test na 4 s po potezu kako bi ostala rezerva prije GUI roka.

`arena.py --train` je odvojeni ručni režim koji prepisuje lokalni `kandidat.json`. Adapter `trenirani_agent.py` služi za testiranje tog kandidata bez aktivacije. Za redovni trening koristi **TRENING.bat**. Adapter `osnovni_v3.py` uvijek učitava osnovne vrijednosti V3.

## Rezultati ove isporuke

Aktivna je osnovna V3. U folderu `mjerenja` su izlazi testova. Rezultati su iz ovog okruženja, uz paralelne procese i promjenljivo opterećenje. U svakom paru obje verzije imaju isto otvaranje i mijenjaju boje.

| Poređenje | Sekundi po potezu | Pobjede prve verzije | Početni seed otvaranja |
|---|---:|---:|---:|
| Osnovna V3 protiv V2 | 0,05 | 20/24 | 70000 |
| Osnovna V3 protiv V2 | 0,12 | 20/30, crni 11/15 | 170000 |
| Osnovna V3 protiv V2 | 0,25 | 10/16 | 90000 |
| Kandidat protiv osnovne V3 | 0,15 | 14/20 | 500000 |
| Kandidat protiv osnovne V3 | 0,35 | 15/30, crni 5/15 | 80000 |

Kandidat u `kandidat.json` nastao je komandom `python arena.py --train 12 --pairs 5 --seconds 0.15 --workers 6`. Pet od 12 izmjena prošlo je prvi krug. Trening sa prvom kontrolom trajao je 4 min 39 s, a dodatna kontrola 1 min 59 s. Zaseban probni trening sa jednim kandidatom i dva procesa završio je sa 16/30 u kontroli. Oba kandidata ostala su neaktivna. Nakon ovih mjerenja u automatski izbor dodata je i provjera po boji. Datoteka testovi.txt prikazuje testove praga sa simuliranim rezultatima.

Na tri početna poteza u tri pokretanja najduži odziv osnovne V3 bio je 3,8191 s, a kandidata 3,7395 s. Kompletni mečevi pri 3,5 s nisu mjereni. GUI je provjeren testovima logike i komunikacije bez otvaranja grafičkog prozora na Windowsu.
