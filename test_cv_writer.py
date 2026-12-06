from cv_writer.extractor import extract_text_from_pdf, read_job_offer
from cv_writer.analyzer import compare_cv_offer
from cv_writer.rewriter import rewrite_cv
from cv_writer.docx_builder import build_docx
from cv_writer.pdf_builder import build_pdf

# Beddel "hp" ila l'ism dyal session dyalek mokhtalef
CV_PATH = r"C:\Users\hp\Desktop\cv_test.pdf"
OFFER_PATH = r"C:\Users\hp\Desktop\offre_test.txt"

cv_text = extract_text_from_pdf(CV_PATH)
offer_text = read_job_offer(OFFER_PATH)

comparison = compare_cv_offer(cv_text, offer_text)
print("Competences en commun :", comparison["matched"])
print("Competences manquantes :", comparison["missing"])
print("Score avant :", comparison["score"], "%")

print("Reecriture en cours (10 a 30 secondes)...")
data, avertissements = rewrite_cv(cv_text, offer_text, comparison)

if avertissements:
    print("A verifier :")
    for a in avertissements:
        print(" -", a)

print("DOCX genere :", build_docx(data, "output/cv_adapte.docx"))
print("PDF genere  :", build_pdf(data, "output/cv_adapte.pdf"))