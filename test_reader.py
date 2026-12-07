import sys

from cv_tools.lecteur import decouper_cv, decouper_offre, lire_fichier


def afficher(titre, sections):
    print(f"\n=== {titre} ===")
    for nom, contenu in sections.items():
        print(f"[{nom}] {len(contenu)} caractères")
        print("   " + contenu[:150].replace("\n", " | "))


if len(sys.argv) < 2:
    print("Usage : python test_reader.py chemin_du_cv [chemin_de_l_offre]")
    sys.exit(1)

cv = decouper_cv(lire_fichier(sys.argv[1]))
print("Contact trouvé :", cv["contact"])
afficher("SECTIONS DU CV", cv["sections"])

if len(sys.argv) >= 3:
    offre = decouper_offre(lire_fichier(sys.argv[2]))
    print("\nTitre de l'offre :", offre["titre"])
    afficher("SECTIONS DE L'OFFRE", offre["sections"])