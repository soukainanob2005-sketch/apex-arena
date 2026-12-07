import sys

from cv_tools.lien import recuperer_offre

if len(sys.argv) < 2:
    print("Usage : python test_lien.py https://adresse-de-l-offre")
    sys.exit(1)

try:
    texte = recuperer_offre(sys.argv[1])
    print(f"OK : {len(texte)} caractères lus.\n")
    print(texte[:600])
except ValueError as e:
    print("ÉCHEC :", e)