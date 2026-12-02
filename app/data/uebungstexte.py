"""Ausfuehrung und typischer Fehler fuer die Uebungen, die im Katalog ohne Text standen.

Bis 2026-11-29 hatten 81 der 236 Uebungen keine Ausfuehrung und 139 keinen
Fehlerhinweis; die Uebungsseite zeigte dort nur Name und Bild. Die Texte stehen
hier statt in ``uebungskatalog.py``, damit der Nachtrag eine Datei ist und nicht
hundertsechzig verstreute Einschuebe. ``uebungskatalog._texte_nachtragen``
fuellt damit nur **leere** Felder; ``tests/test_uebungstexte.py`` haelt fest,
dass hier nichts steht, was der Katalog schon selbst sagt, und dass jede
Uebung danach beide Texte traegt.

Wer eine neue Uebung anlegt, schreibt ihre Texte direkt in den Katalog.

Form wie im Katalog: ``ausfuehrung`` sagt, wie es geht, ``fehler`` nennt den
haeufigsten Fehler und wie man ihn abstellt.
"""

from __future__ import annotations

NACHTRAG: dict[str, dict[str, str]] = {
    # --- Brust ---
    "Breite Liegestütze": {
        "fehler": "Ellenbogen zeigen gerade zur Seite. Leicht nach hinten anwinkeln, sonst klemmt die Schulter."},
    "Plyometrische Liegestütze": {
        "fehler": "Hart und mit gestreckten Armen landen. Weich abfangen und direkt in die nächste Wiederholung gehen."},
    "Liegestütze auf Griffen": {
        "fehler": "Unten die Schultern hängen lassen. Nur so tief, wie die Schulter stabil bleibt."},
    "Kurzhantel-Überzüge": {
        "fehler": "Arme zu stark beugen, dann wird es ein Trizepsdrücken. Ellenbogen leicht gebeugt und fest lassen."},
    "Enges Kurzhanteldrücken": {
        "fehler": "Ellenbogen gehen nach außen. Eng am Körper führen, sonst arbeitet wieder die Brust."},
    "Schrägbankdrücken": {
        "ausfuehrung": "Bank auf 30 bis 45 Grad, Stange zur oberen Brust senken und gerade nach oben drücken. "
                       "Schulterblätter zusammen und unten.",
        "fehler": "Bank zu steil, dann übernimmt die Schulter. Mehr als 45 Grad ist Schulterdrücken."},
    "Kabelzug-Crossover": {
        "fehler": "Mit Schwung und gebeugten Armen ziehen. Ellenbogen fest leicht gebeugt, langsam zurück."},
    "Butterfly": {
        "ausfuehrung": "Sitz so einstellen, dass die Griffe auf Brusthöhe liegen. Arme im Bogen vor der Brust "
                       "zusammenführen und langsam öffnen.",
        "fehler": "Zu weit nach hinten öffnen. Nur so weit, wie die Schulter vorne nicht zieht."},
    "Band-Fliegende": {
        "fehler": "Band zu stark, dann wird es ein Drücken. Arme bleiben leicht gebeugt und ändern den Winkel nicht."},
    "Dips mit Zusatzgewicht": {
        "fehler": "Zu tief mit schwerem Gewicht. Bis der Oberarm parallel zum Boden ist, nicht tiefer."},
    # --- Ruecken ---
    "Klimmzüge neutraler Griff": {
        "fehler": "Nur halb hochziehen. Brust zu den Griffen, unten ganz strecken."},
    "Klimmzüge mit Zusatzgewicht": {
        "fehler": "Mit dem Gewicht die Strecke kürzen. Weniger Gewicht, dafür unten ganz hängen und oben Kinn über die Stange."},
    "Archer-Klimmzüge": {
        "fehler": "Der gestreckte Arm zieht mit. Er hilft nur so viel wie nötig, die Arbeit macht die Zugseite."},
    "Kinnstange-Hang": {
        "fehler": "Passiv in den Schultern hängen. Schulterblätter leicht nach unten ziehen, Ohren weg von den Schultern."},
    "Tisch-Rudern": {
        "fehler": "Hüfte sackt durch. Körper in einer Linie wie bei der Liegestütze, Tisch vorher auf Stabilität prüfen."},
    "Kurzhantelrudern beidarmig": {
        "fehler": "Rücken rundet sich. Brust raus, Blick zum Boden, nur so weit vorbeugen, wie der Rücken gerade bleibt."},
    "Kurzhantel-Überzüge liegend": {
        "ausfuehrung": "Rückenlage auf der Bank, Hantel mit beiden Händen über der Brust. Mit leicht gebeugten Armen "
                       "im Bogen hinter den Kopf senken und zurückziehen.",
        "fehler": "Zu tief senken und ins Hohlkreuz gehen. Nur bis die Arme neben dem Kopf sind, Bauch fest."},
    "Band-Latzug": {
        "fehler": "Mit dem Oberkörper nach hinten kippen. Aufrecht bleiben, Ellenbogen nach unten zur Hüfte ziehen."},
    "Band-Rudern": {
        "ausfuehrung": "Band auf Bauchhöhe befestigen oder um die Füße legen. Aufrecht sitzen, Ellenbogen nah am "
                       "Körper zur Hüfte ziehen, Schulterblätter zusammen.",
        "fehler": "Schultern ziehen nach oben. Schultern unten lassen, der Zug kommt aus dem Rücken."},
    "Band-Pull-Aparts": {
        "fehler": "Arme sinken ab und die Rippen gehen nach vorne. Arme auf Schulterhöhe, Bauch fest."},
    "Latzug": {
        "ausfuehrung": "Stange etwas breiter als schulterbreit greifen, Knie unter dem Polster. Stange zur oberen "
                       "Brust ziehen, oben ganz strecken.",
        "fehler": "Stange in den Nacken ziehen oder weit nach hinten lehnen. Leicht zurücklehnen, Stange vor den Kopf."},
    "Latzug Untergriff": {
        "ausfuehrung": "Stange schulterbreit im Untergriff, Handflächen zu dir. Zur Brust ziehen, Ellenbogen nah am Körper.",
        "fehler": "Nur mit den Armen ziehen. Erst die Schultern nach unten, dann die Ellenbogen zur Hüfte."},
    "Kabelrudern sitzend": {
        "ausfuehrung": "Aufrecht sitzen, Knie leicht gebeugt. Griff zum Bauch ziehen, Schulterblätter zusammen, "
                       "langsam nach vorne strecken.",
        "fehler": "Mit dem Oberkörper vor und zurück schwingen. Der Oberkörper bleibt ruhig, nur die Arme bewegen sich."},
    "Langhantelrudern": {
        "ausfuehrung": "Hüfte nach hinten schieben, Oberkörper etwa 45 Grad vorgebeugt. Stange zum Bauchnabel ziehen, "
                       "kontrolliert absenken.",
        "fehler": "Runder Rücken und Schwung aus der Hüfte. Gewicht senken, bis der Rücken gerade bleibt."},
    "Face Pulls": {
        "fehler": "Zu schwer, dann wird es ein Rudern. Leichtes Gewicht, Hände enden neben den Ohren."},
    "Hyperextensions": {
        "ausfuehrung": "Hüfte am Polster, Füße fest. Oberkörper gerade absenken und anheben, bis der Körper eine Linie bildet.",
        "fehler": "Oben ins Hohlkreuz überstrecken. Bei der geraden Linie aufhören."},
    "Superman": {
        "fehler": "Kopf in den Nacken reißen. Blick zum Boden, der Nacken bleibt lang."},
    # --- Schultern ---
    "Arnold-Drücken": {
        "fehler": "Drehung und Drücken nacheinander. Beides in einer fließenden Bewegung."},
    "Seitheben am Band": {
        "fehler": "Mit den Schultern zu den Ohren heben. Arme leicht gebeugt, Ellenbogen führen, oben bei Schulterhöhe stoppen."},
    "Frontheben": {
        "fehler": "Mit Schwung aus dem Rücken. Gewicht senken, Oberkörper bleibt still."},
    "Pike-Liegestütze erhöht": {
        "fehler": "Kopf vor die Hände senken. Der Kopf kommt zwischen den Händen nach unten, sonst arbeitet die Brust."},
    "Handstand halten": {
        "ausfuehrung": "Hände schulterbreit vor der Wand, mit den Beinen hochschwingen und die Fersen an die Wand legen. "
                       "Arme gestreckt, durch die Schultern nach oben drücken.",
        "fehler": "Ins Hohlkreuz fallen. Bauch und Gesäß anspannen, Rippen zu den Hüften ziehen."},
    "Schulterdrücken": {
        "ausfuehrung": "Stehend, Stange vor den Schultern. Gerade über den Kopf drücken, oben den Kopf leicht durch "
                       "die Arme schieben.",
        "fehler": "Weit nach hinten lehnen. Gesäß und Bauch fest, der Oberkörper bleibt aufrecht."},
    "Reverse Flys": {
        "ausfuehrung": "Vorgebeugt mit geradem Rücken, Arme hängen. Mit leicht gebeugten Armen seitlich bis auf "
                       "Schulterhöhe heben.",
        "fehler": "Schulterblätter zusammendrücken und daraus ein Rudern machen. Die Bewegung kommt aus der hinteren Schulter."},
    "Kubanische Rotation": {
        "fehler": "Zu schwer und mit Schwung. Langsam drehen, die Ellenbogen bleiben auf Schulterhöhe."},
    # --- Arme ---
    "Hammer-Curls": {
        "fehler": "Ellenbogen wandern nach vorne. Oberarme bleiben am Körper."},
    "Konzentrationscurls": {
        "fehler": "Oben das Handgelenk abknicken. Handgelenk gerade, oben kurz halten."},
    "Schrägbank-Curls": {
        "fehler": "Schultern rollen nach vorne. Rücken an der Lehne, die Oberarme bleiben senkrecht."},
    "Band-Curls": {
        "ausfuehrung": "Auf das Band stellen, Enden im Untergriff. Ellenbogen am Körper, Hände zu den Schultern beugen.",
        "fehler": "Unten das Band locker lassen. Abstand so wählen, dass es auch unten Spannung hat."},
    "Bizeps-Curls Langhantel": {
        "ausfuehrung": "Stehend, Stange schulterbreit im Untergriff. Ellenbogen am Körper, Stange zu den Schultern "
                       "beugen und langsam senken.",
        "fehler": "Mit dem Rücken schwingen. Gewicht senken, der Oberkörper bleibt still."},
    "Chin-Up-Halten": {
        "fehler": "Kinn auf der Stange ablegen und den Kopf überstrecken. Kinn knapp über der Stange, Brust zur Stange."},
    "Trizeps-Kickbacks": {
        "ausfuehrung": "Vorgebeugt, eine Hand abgestützt. Oberarm parallel zum Körper, Unterarm nach hinten strecken "
                       "und langsam zurückbeugen.",
        "fehler": "Oberarm schwingt mit. Er bleibt fest am Körper, nur der Unterarm bewegt sich."},
    "Überkopf-Trizepsdrücken": {
        "fehler": "Ellenbogen gehen weit auseinander. Eng am Kopf halten, Rippen nicht nach vorne schieben."},
    "Trizepsdrücken am Kabel": {
        "ausfuehrung": "Vor dem Kabelzug, Ellenbogen seitlich am Körper. Griff nach unten strecken, oben bis zum "
                       "rechten Winkel zurück.",
        "fehler": "Ellenbogen wandern nach vorne und die Schulter drückt mit. Oberarme fest am Körper."},
    "Band-Trizepsdrücken": {
        "ausfuehrung": "Band oben befestigen, Ellenbogen am Körper. Hände nach unten strecken und langsam zurück.",
        "fehler": "Mit dem Oberkörper ins Band lehnen. Aufrecht stehen, nur die Unterarme bewegen."},
    "Handgelenks-Curls": {
        "ausfuehrung": "Unterarme auf den Oberschenkeln, Handflächen nach oben, Handgelenke über dem Knie. Hantel "
                       "ablassen und mit dem Handgelenk hochbeugen.",
        "fehler": "Unterarme heben sich mit. Sie bleiben liegen, nur das Handgelenk bewegt sich."},
    "Umgekehrte Handgelenks-Curls": {
        "ausfuehrung": "Wie Handgelenks-Curls, aber Handflächen nach unten. Handrücken zur Decke heben.",
        "fehler": "Zu schwer. Die Strecker sind schwächer als die Beuger, mit wenig Gewicht beginnen."},
    "Farmers Walk": {
        "fehler": "Schultern fallen nach vorne und der Schritt wird hastig. Schultern zurück, kurze ruhige Schritte."},
    # --- Beine ---
    "Sumo-Kniebeugen": {
        "fehler": "Knie fallen nach innen. Knie zeigen in Richtung der Zehen."},
    "Ausfallschritte": {
        "ausfuehrung": "Großer Schritt nach vorne, hinteres Knie Richtung Boden senken, über die vordere Ferse zurück "
                       "in den Stand.",
        "fehler": "Vorderes Knie knickt nach innen. Knie über dem Fuß halten, der Schritt darf länger sein."},
    "Rückwärts-Ausfallschritte": {
        "fehler": "Gewicht landet auf dem hinteren Bein. Das vordere Bein trägt, das hintere tippt nur ab."},
    "Sissy-Kniebeugen": {
        "fehler": "Hüfte knickt ein und es wird eine normale Kniebeuge. Hüfte gestreckt lassen, an einer Wand festhalten."},
    "Wandsitzen": {
        "ausfuehrung": "Rücken an die Wand, nach unten gleiten, bis Knie und Hüfte im rechten Winkel stehen. Halten.",
        "fehler": "Hände auf die Oberschenkel stützen. Arme hängen lassen oder vor der Brust kreuzen."},
    "Glute Bridge": {
        "fehler": "Oben ins Hohlkreuz drücken. Becken nur bis zur geraden Linie heben, das Gesäß anspannen."},
    "Einbeinige Glute Bridge": {
        "ausfuehrung": "Rückenlage, ein Fuß aufgestellt, das andere Bein gestreckt in der Luft. Becken über die Ferse "
                       "hochdrücken.",
        "fehler": "Becken kippt zur Seite. Beide Hüftknochen bleiben auf einer Höhe."},
    "Hip Thrusts einbeinig": {
        "ausfuehrung": "Schulterblätter auf Stuhl oder Sofa, ein Fuß am Boden. Becken hochdrücken, oben kurz halten.",
        "fehler": "Über den Rücken drücken statt über das Gesäß. Kinn zur Brust, Rippen unten lassen."},
    "Wadenheben einbeinig": {
        "fehler": "Federnd und schnell. Unten eine Sekunde dehnen, oben eine Sekunde halten."},
    "Wadenheben sitzend": {
        "fehler": "Nur halber Weg. Ferse unten ganz tief, oben bis auf die Zehenballen."},
    "Step-Ups": {
        "ausfuehrung": "Ganzer Fuß auf Stuhl oder Stufe, über dieses Bein aufsteigen, oben aufrichten und langsam "
                       "zurück.",
        "fehler": "Mit dem unteren Bein abstoßen. Das obere Bein macht die Arbeit, das untere hilft nicht mit."},
    "Seitliche Ausfallschritte": {
        "ausfuehrung": "Breiter Schritt zur Seite, Hüfte nach hinten setzen, das andere Bein bleibt gestreckt. "
                       "Zurück in die Mitte drücken.",
        "fehler": "Ferse des gebeugten Beins hebt ab. Ganzer Fuß bleibt am Boden, nur so tief wie möglich."},
    "Goblet-Kniebeugen": {
        "fehler": "Hantel sinkt vom Körper weg und der Rücken rundet. Hantel an der Brust halten, Ellenbogen zwischen die Knie."},
    "Kurzhantel-Ausfallschritte": {
        "ausfuehrung": "Hanteln seitlich halten, großer Schritt nach vorne, hinteres Knie Richtung Boden. Über die "
                       "vordere Ferse zurück.",
        "fehler": "Oberkörper kippt nach vorne. Aufrecht bleiben, Blick nach vorne."},
    "Einbeiniges Kreuzheben": {
        "ausfuehrung": "Auf einem Bein stehen, Hantel in der Gegenhand. Hüfte nach hinten schieben, das freie Bein "
                       "nach hinten strecken, bis der Oberkörper fast waagrecht ist. Aufrichten.",
        "fehler": "Hüfte dreht auf. Beide Hüftknochen zeigen zum Boden, das hintere Bein zeigt mit den Zehen nach unten."},
    "Kurzhantel-Bulgarische Kniebeugen": {
        "ausfuehrung": "Hinterer Fuß auf Stuhl oder Bank, Hanteln seitlich. Senkrecht nach unten senken, bis das "
                       "hintere Knie fast den Boden berührt.",
        "fehler": "Vorderer Fuß zu nah am Stuhl, dann hebt die Ferse ab. Weit genug vorne stehen."},
    "Kurzhantel-Wadenheben": {
        "ausfuehrung": "Hanteln seitlich, Fußballen auf einer Stufe. Ferse tief senken, auf die Zehenballen drücken.",
        "fehler": "Knie beugen und mitwippen. Knie fast gestreckt, die Bewegung kommt nur aus dem Sprunggelenk."},
    "Kurzhantel-Hip-Thrusts": {
        "ausfuehrung": "Schulterblätter auf der Bank, Hantel auf der Hüfte. Becken hochdrücken, bis der Oberkörper "
                       "waagrecht ist, oben halten.",
        "fehler": "Füße zu weit vorne, dann arbeitet die Beinrückseite. Oben steht das Schienbein senkrecht."},
    "Kniebeugen": {
        "ausfuehrung": "Stange auf dem oberen Rücken, Füße schulterbreit. Hüfte nach hinten und unten, bis die "
                       "Oberschenkel mindestens waagrecht sind, dann hochdrücken.",
        "fehler": "Knie fallen nach innen oder die Ferse hebt ab. Knie über die Zehen schieben, Gewicht auf dem ganzen Fuß."},
    "Frontkniebeugen": {
        "ausfuehrung": "Stange vorne auf den Schultern, Ellenbogen hoch. Aufrecht tief beugen und hochdrücken.",
        "fehler": "Ellenbogen sinken ab und die Stange rutscht nach vorne. Ellenbogen bleiben die ganze Zeit oben."},
    "Rumänisches Kreuzheben": {
        "ausfuehrung": "Stange in den Händen, Knie leicht gebeugt. Hüfte nach hinten schieben, Stange nah an den "
                       "Beinen bis unter die Knie, dann Hüfte nach vorne.",
        "fehler": "Rücken rundet sich oder die Stange entfernt sich von den Beinen. Nur so tief, wie der Rücken gerade bleibt."},
    "Hip Thrusts": {
        "ausfuehrung": "Schulterblätter auf der Bank, Stange gepolstert auf der Hüfte. Becken hochdrücken, oben das "
                       "Gesäß fest anspannen.",
        "fehler": "Oben ins Hohlkreuz drücken. Kinn zur Brust, Becken leicht nach hinten kippen."},
    "Beinpresse": {
        "ausfuehrung": "Rücken ganz am Polster, Füße schulterbreit auf der Platte. Knie zur Brust senken und "
                       "wegdrücken, ohne die Knie ganz durchzustrecken.",
        "fehler": "Unten hebt das Becken vom Polster ab. Nur so tief, wie der untere Rücken anliegt."},
    "Beinstrecker": {
        "ausfuehrung": "Knie auf Höhe der Drehachse, Polster über dem Sprunggelenk. Beine strecken, oben kurz halten, "
                       "langsam senken.",
        "fehler": "Mit Schwung hochtreten. Langsam und kontrolliert, das Gewicht nicht unten aufschlagen lassen."},
    "Beinbeuger": {
        "ausfuehrung": "Knie auf Höhe der Drehachse, Polster über der Ferse. Fersen zum Gesäß ziehen, langsam strecken.",
        "fehler": "Hüfte hebt vom Polster ab. Becken bleibt liegen, sonst hilft der Rücken."},
    "Wadenheben stehend": {
        "ausfuehrung": "Schultern unter den Polstern, Fußballen auf der Kante. Ferse tief senken und hochdrücken.",
        "fehler": "Mit den Knien federn. Knie fast gestreckt, Bewegung nur aus dem Sprunggelenk."},
    # --- Rumpf ---
    "Seitlicher Plank": {
        "ausfuehrung": "Seitlich auf dem Unterarm, Ellenbogen unter der Schulter, Füße übereinander. Becken heben, "
                       "bis der Körper eine Linie bildet.",
        "fehler": "Becken sinkt ab oder schiebt nach hinten. Hüfte nach vorne und oben, Körper in einer Linie."},
    "Hollow Hold": {
        "fehler": "Lende hebt vom Boden ab. Beine höher halten oder Knie beugen, bis der Rücken wieder anliegt."},
    "Crunches": {
        "ausfuehrung": "Rückenlage, Füße aufgestellt. Schultern vom Boden heben, Rippen Richtung Becken rollen, "
                       "langsam zurück.",
        "fehler": "Am Kopf ziehen. Hände nur leicht an die Schläfen, Blick schräg nach oben."},
    "Toes to Bar": {
        "ausfuehrung": "An der Stange hängen, Arme gestreckt. Beine gestreckt anheben, bis die Zehen die Stange berühren.",
        "fehler": "Mit dem ganzen Körper schwingen. Schultern aktiv nach unten, Schwung nach jeder Wiederholung abbremsen."},
    "Russian Twists": {
        "ausfuehrung": "Sitzen, Oberkörper leicht zurückgelehnt, Füße am Boden oder angehoben. Oberkörper von Seite "
                       "zu Seite drehen.",
        "fehler": "Nur die Arme bewegen. Die Schultern drehen mit, der Rücken bleibt lang."},
    "Mountain Climbers": {
        "ausfuehrung": "Liegestützposition, Knie im Wechsel schnell zur Brust ziehen.",
        "fehler": "Gesäß wandert nach oben. Hüfte auf Schulterhöhe halten, die Hände bleiben unter den Schultern."},
    "Dead Bug": {
        "fehler": "Zu schnell, dann hebt die Lende ab. Langsam ausatmen und nur so weit strecken, wie der Rücken am Boden bleibt."},
    "Bird Dog": {
        "ausfuehrung": "Vierfüßlerstand, gegenüberliegenden Arm und Bein waagrecht strecken, kurz halten, wechseln.",
        "fehler": "Becken kippt zur Seite. Ein Glas Wasser auf dem unteren Rücken dürfte nicht umfallen."},
    "Cable Woodchops": {
        "ausfuehrung": "Seitlich zum Kabelzug, Griff mit beiden Händen. Diagonal von oben nach unten ziehen, die "
                       "Drehung kommt aus Hüfte und Rumpf.",
        "fehler": "Nur mit den Armen ziehen. Arme bleiben fast gestreckt, der Oberkörper dreht."},
    "Band-Pallof-Press": {
        "fehler": "Mit dem Oberkörper der Drehung nachgeben. Weiter vom Anker weg erst, wenn die Hände still vor der Brust bleiben."},
    "Kurzhantel-Seitbeugen": {
        "ausfuehrung": "Aufrecht stehen, Hantel in einer Hand. Zur Hantelseite neigen und über die Gegenseite "
                       "aufrichten.",
        "fehler": "Nach vorne beugen oder drehen. Die Bewegung bleibt genau seitlich."},
    # --- Cardio ---
    "Seilspringen": {
        "ausfuehrung": "Locker auf den Fußballen springen, das Seil aus den Handgelenken drehen.",
        "fehler": "Zu hoch springen und mit den Armen kreisen. Nur wenige Zentimeter hoch, Ellenbogen am Körper."},
    "Burpees": {
        "ausfuehrung": "Aus dem Stand in die Hocke, Hände auf den Boden, in den Liegestütz springen, zurück in die "
                       "Hocke und hochspringen.",
        "fehler": "Im Liegestütz hängt die Hüfte durch. Bauch fest, lieber langsamer und sauber."},
    "Hampelmänner": {
        "ausfuehrung": "Beine grätschen und Arme über den Kopf, zurück in die Ausgangsstellung, gleichmäßiger Takt.",
        "fehler": "Auf den Fersen landen. Auf den Fußballen bleiben, Knie leicht gebeugt."},
    "Hohe Kniehebeläufe": {
        "ausfuehrung": "Auf der Stelle laufen, Knie bis auf Hüfthöhe heben, Arme laufen mit.",
        "fehler": "Nach hinten lehnen. Oberkörper aufrecht, Knie lieber etwas tiefer."},
    "Treppenlaufen": {
        "ausfuehrung": "Treppe zügig hoch, den ganzen Fuß auf die Stufe, ruhig wieder hinunter gehen.",
        "fehler": "Hinunter rennen. Abwärts ist das Knie am stärksten belastet, dort gehen."},
    "Laufband": {
        "ausfuehrung": "Tempo und Steigung einstellen, aufrecht laufen oder zügig gehen, die Griffe nicht festhalten.",
        "fehler": "An den Griffen festhalten. Das nimmt dem Körper die Arbeit ab, lieber Tempo senken."},
    "Rudergerät": {
        "ausfuehrung": "Erst Beine strecken, dann Oberkörper leicht zurück, dann Arme zum Bauch. Zurück in "
                       "umgekehrter Reihenfolge.",
        "fehler": "Mit den Armen anfangen. Die Kraft kommt zu zwei Dritteln aus den Beinen."},
    "Ergometer": {
        "ausfuehrung": "Sattel so hoch, dass das Knie unten fast gestreckt ist. Gleichmäßig treten, Widerstand nach Puls.",
        "fehler": "Sattel zu tief. Das belastet das Knie, unten bleibt nur eine leichte Beugung."},
    "Joggen": {
        "fehler": "Zu schnell anfangen. Wer nicht mehr reden kann, läuft zu schnell für lockere Ausdauer."},
    "Zügiges Gehen": {
        "fehler": "Schlendern. Das Tempo muss den Atem etwas beschleunigen, sonst zählt es kaum als Ausdauer."},
    "Crosstrainer": {
        "ausfuehrung": "Aufrecht stehen, ganze Füße auf den Pedalen, Arme schieben und ziehen mit.",
        "fehler": "Auf die Griffe lehnen. Aufrecht bleiben, das Gewicht liegt auf den Beinen."},
    "Schattenboxen": {
        "fehler": "Arme ganz durchstrecken und die Deckung fallen lassen. Schläge kurz vor dem Strecken stoppen, Hände zurück zum Kinn."},
    "Skater-Sprünge": {
        "fehler": "Mit gestrecktem Knie landen. Weich in ein gebeugtes Knie springen und kurz halten."},
    "Kettlebell-Swing Intervalle": {
        "fehler": "Aus den Armen heben oder in die Hocke gehen. Die Hüfte schiebt nach vorne, die Arme führen nur."},
    # --- Dehnung ---
    "Brustdehnung an der Wand": {
        "ausfuehrung": "Seitlich zur Wand, Unterarm auf Schulterhöhe an die Wand legen. Oberkörper langsam von der "
                       "Wand wegdrehen.",
        "fehler": "Zu weit drehen, bis es in der Schulter sticht. Nur bis zu einem Ziehen in der Brust."},
    "Brustdehnung liegend": {
        "ausfuehrung": "Rückenlage, Arme seitlich ausgebreitet, Handflächen nach oben. Schwerkraft arbeiten lassen.",
        "fehler": "Ins Hohlkreuz gehen. Knie aufstellen, dann bleibt der untere Rücken am Boden."},
    "Schulterdehnung Türrahmen": {
        "ausfuehrung": "Unterarme links und rechts an den Türrahmen, Ellenbogen auf Schulterhöhe. Mit einem Schritt "
                       "nach vorne lehnen.",
        "fehler": "Ellenbogen über Schulterhöhe. Das belastet die Schulter, auf Schulterhöhe oder knapp darunter bleiben."},
    "Schulterdehnung quer": {
        "ausfuehrung": "Einen Arm gestreckt vor der Brust zur Gegenseite führen, mit der anderen Hand am Oberarm "
                       "heranziehen.",
        "fehler": "Schulter zieht zum Ohr hoch. Schulter unten lassen, am Oberarm ziehen, nicht am Ellenbogen."},
    "Überkopf-Trizepsdehnung": {
        "ausfuehrung": "Einen Arm über den Kopf heben, Hand zwischen die Schulterblätter. Mit der anderen Hand den "
                       "Ellenbogen sanft nach hinten drücken.",
        "fehler": "Kopf nach vorne drücken lassen. Kopf aufrecht, Rippen nicht nach vorne schieben."},
    "Bizeps-Wanddehnung": {
        "ausfuehrung": "Handfläche auf Schulterhöhe an die Wand, Finger nach hinten, Arm gestreckt. Oberkörper "
                       "langsam von der Wand wegdrehen.",
        "fehler": "Arm beugen. Gestreckt lassen, sonst dehnt der Bizeps nicht."},
    "Unterarm-Beugerdehnung": {
        "ausfuehrung": "Arm gestreckt nach vorne, Handfläche nach oben. Mit der anderen Hand die Finger nach unten "
                       "zurückziehen.",
        "fehler": "Ellenbogen beugen. Arm bleibt gestreckt, nur sanft ziehen."},
    "Unterarm-Streckerdehnung": {
        "ausfuehrung": "Arm gestreckt nach vorne, Handrücken nach oben. Mit der anderen Hand die Hand nach unten "
                       "zum Körper drücken.",
        "fehler": "Ruckartig drücken. Langsam in die Dehnung gehen und halten."},
    "Latissimus-Dehnung seitlich": {
        "ausfuehrung": "Stehend einen Arm über den Kopf strecken, mit der anderen Hand das Handgelenk greifen und "
                       "den Oberkörper zur Seite neigen.",
        "fehler": "Nach vorne kippen. Genau seitlich neigen, die Hüfte schiebt leicht zur Gegenseite."},
    "Kindshaltung": {
        "ausfuehrung": "Knien, Gesäß auf die Fersen, Oberkörper nach vorne ablegen, Arme lang nach vorne. Ruhig atmen.",
        "fehler": "Gesäß hebt von den Fersen ab. Knie etwas weiter öffnen, dann sinkt die Hüfte."},
    "Katzenbuckel": {
        "ausfuehrung": "Vierfüßlerstand. Ausatmend den Rücken rund machen, Kinn zur Brust. Einatmend das Brustbein "
                       "nach vorne schieben und den Rücken senken. Langsam im Wechsel.",
        "fehler": "Nur den Nacken bewegen. Die ganze Wirbelsäule rollt mit, Wirbel für Wirbel."},
    "Kobra-Dehnung": {
        "ausfuehrung": "Bauchlage, Hände unter den Schultern. Oberkörper langsam anheben, das Becken bleibt am Boden.",
        "fehler": "Schultern zu den Ohren ziehen. Schultern unten und hinten, nur so hoch, wie der untere Rücken es erlaubt."},
    "Drehsitz (Wirbelsäulen-Rotation)": {
        "ausfuehrung": "Sitzend ein Bein über das andere stellen, mit dem Gegenarm am Knie zur Seite des aufgestellten "
                       "Beins drehen.",
        "fehler": "Rund werden. Erst aufrichten, dann drehen."},
    "Seitliche Rumpfdehnung stehend": {
        "ausfuehrung": "Stehend einen Arm über den Kopf, Oberkörper zur Gegenseite neigen.",
        "fehler": "Nach vorne oder hinten ausweichen. Wie zwischen zwei Glasscheiben bleiben."},
    "Nackendehnung seitlich": {
        "ausfuehrung": "Aufrecht sitzen, Kopf zur Seite neigen, Ohr zur Schulter. Die Gegenschulter sinkt nach unten.",
        "fehler": "Mit der Hand am Kopf ziehen. Höchstens die Hand auflegen, das Gewicht reicht."},
    "Oberer-Trapez-Dehnung": {
        "ausfuehrung": "Kopf zur Seite neigen und leicht zur Achsel drehen, die Hand der Gegenseite hält sich am "
                       "Stuhl fest.",
        "fehler": "Schulter zieht mit hoch. Die Gegenschulter bleibt unten, sonst dehnt sich nichts."},
    "Quad-Dehnung stehend": {
        "ausfuehrung": "Auf einem Bein stehen, den anderen Fuß am Sprunggelenk greifen und die Ferse zum Gesäß ziehen. "
                       "Knie zeigen nach unten.",
        "fehler": "Knie wandert nach vorne oder zur Seite. Knie nebeneinander, Becken leicht nach vorne schieben."},
    "Hüftbeuger-Dehnung (Ausfallschritt)": {
        "ausfuehrung": "Kniender Ausfallschritt, hinteres Knie am Boden. Gesäß anspannen und das Becken nach vorne "
                       "schieben.",
        "fehler": "Ins Hohlkreuz fallen. Bauch fest, die Dehnung kommt aus dem Becken, nicht aus dem Rücken."},
    "Beinrückseiten-Dehnung stehend": {
        "ausfuehrung": "Ferse auf eine niedrige Erhöhung, Bein gestreckt, Zehen hoch. Mit geradem Rücken aus der "
                       "Hüfte nach vorne neigen.",
        "fehler": "Rücken rund machen, um tiefer zu kommen. Gerade bleiben, die Brust zeigt zum Fuß."},
    "Beinrückseiten-Dehnung sitzend": {
        "ausfuehrung": "Sitzend, Beine gestreckt. Aus der Hüfte nach vorne neigen und zu den Füßen greifen.",
        "fehler": "Mit rundem Rücken nach vorne ziehen. Lieber Knie leicht beugen und den Rücken gerade halten."},
    "Adduktoren-Dehnung sitzend": {
        "ausfuehrung": "Sitzend, Fußsohlen aneinander, Fersen nah am Körper. Knie Richtung Boden sinken lassen.",
        "fehler": "Mit den Händen auf die Knie drücken. Die Knie sinken von allein, aufrecht sitzen reicht."},
    "Gesäßdehnung liegend (Piriformis)": {
        "ausfuehrung": "Rückenlage, einen Knöchel auf das andere Knie legen, das untere Bein zur Brust ziehen.",
        "fehler": "Kopf und Schultern heben ab. Kopf ablegen, Hände hinter dem Oberschenkel."},
    "Tauben-Pose": {
        "ausfuehrung": "Aus dem Vierfüßlerstand ein Knie nach vorne hinter die Hand legen, das andere Bein lang "
                       "nach hinten. Hüfte sinken lassen.",
        "fehler": "Gewicht fällt auf die Seite des vorderen Beins. Hüfte gerade halten, notfalls ein Kissen unterlegen."},
    "Wadendehnung an der Wand": {
        "ausfuehrung": "Hände an der Wand, ein Bein weit nach hinten, Ferse am Boden, Knie gestreckt. Hüfte zur Wand "
                       "schieben.",
        "fehler": "Ferse hebt ab oder der Fuß dreht nach außen. Ferse unten, Zehen zeigen zur Wand."},
    "Schollenmuskel-Dehnung sitzend": {
        "ausfuehrung": "Sitzend ein Knie gebeugt, Ferse am Boden. Mit einem Handtuch um den Fußballen die Zehen "
                       "zum Körper ziehen.",
        "fehler": "Bein strecken. Das Knie bleibt gebeugt, sonst dehnt der Zwillingsmuskel statt des Schollenmuskels."},
    # --- Mobilitaet ---
    "Schulterkreisen mit Band": {
        "fehler": "Arme beugen, um durchzukommen. Griff weiter machen, die Arme bleiben gestreckt."},
    "Hüftkreisen im Vierfüßlerstand": {
        "ausfuehrung": "Vierfüßlerstand, ein Knie angewinkelt zur Seite heben und in großen Kreisen nach hinten und "
                       "vorne führen.",
        "fehler": "Mit dem ganzen Oberkörper ausweichen. Rumpf ruhig, nur die Hüfte kreist."},
    "Tiefe Hocke halten": {
        "fehler": "Fersen heben ab. Füße etwas weiter und nach außen drehen oder an etwas festhalten."},
    "Weltgrößte Dehnung": {
        "fehler": "Hinteres Knie sinkt ab. Hinteres Bein bleibt gestreckt, die Hüfte tief."},
    "Skapula-Klimmzüge": {
        "fehler": "Arme beugen. Die Arme bleiben gestreckt, nur die Schulterblätter bewegen sich."},
    "Herabschauender Hund": {
        "fehler": "Rücken rund machen, um die Fersen auf den Boden zu bringen. Knie beugen, der Rücken bleibt lang."},
    "Froschdehnung": {
        "fehler": "Zu schnell zu weit. Knie nur so weit öffnen, wie es in der Leiste zieht und nicht schmerzt."},
    "Liegende Drehdehnung": {
        "fehler": "Schulter hebt vom Boden ab. Knie weniger weit sinken lassen, die Schulter bleibt unten."},
    "Faszienrolle Oberschenkel vorne": {
        "fehler": "Schnell hin und her rollen. Langsam, ein Zentimeter pro Sekunde, und Gelenke auslassen."},
    "Faszienrolle Oberschenkel hinten": {
        "fehler": "Über die Kniekehle rollen. Davor aufhören, dort liegen Nerven und Gefäße."},
    "Faszienrolle oberer Rücken": {
        "fehler": "Bis in die Lende rollen. Unterhalb der Rippen aufhören."},
    "Faszienrolle Waden": {
        "fehler": "Auf der Achillessehne rollen. Nur auf dem Muskelbauch, nicht auf der Sehne."},
    "Faden durch die Nadel": {
        "fehler": "Becken schiebt zur Seite. Hüfte bleibt über den Knien, die Drehung kommt aus dem Brustkorb."},
    "Hüfte 90/90": {
        "fehler": "Mit den Händen nach hinten stützen und rund werden. Aufrecht sitzen, Hände notfalls nur leicht auflegen."},
    "Schulter-Dislokationen mit Band": {
        "fehler": "Griff zu eng und dann die Arme beugen. Weit beginnen und erst enger greifen, wenn es gestreckt geht."},
}
