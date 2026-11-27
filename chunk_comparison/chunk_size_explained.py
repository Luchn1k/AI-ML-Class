import os
from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv(override=True)

# =====================================================================
# CHANGE VALUES HERE TO TEST DIFFERENT CHUNK SIZE, OVERLAP & TOP_K
# =====================================================================
chunk_size = 1000
chunk_overlap = 200
top_k = 2
question = "Tell me about The Chronicles of Narnia and Aslan"

# ---------------------------------------------------------------------
# 1. CHUNK SIZE & OVERLAP:
#    - Small (chunk_size = 200, chunk_overlap = 0):
#      Creates many tiny chunks. Sentences get cut off with no connection.
#    - Small with Overlap (chunk_size = 200, chunk_overlap = 50):
#      Repeats 50 chars between chunks so boundary context isn't lost.
#    - Balanced (chunk_size = 1000, chunk_overlap = 200):
#      Each chunk holds complete paragraphs with 20% overlap.
#    - Large (chunk_size = 3000, chunk_overlap = 500):
#      Very few large chunks; mixes multiple topics in one chunk.
#
# 2. TOP_K (Number of most similar chunks retrieved from Vector Store):
#    - Small (top_k = 1):
#      Retrieves only the single closest chunk.
#    - Balanced (top_k = 2 to 4):
#      Retrieves the top matching chunks for more complete context.
#    - Large (top_k = 8+):
#      Retrieves many chunks (often pulling in unrelated parts of the PDF).
# ---------------------------------------------------------------------


# 1. Read the PDF
pdf_path = "docs/10_fantasy_books_guide.pdf"
if not os.path.exists(pdf_path):
    pdf_path = "../docs/10_fantasy_books_guide.pdf"

reader = PdfReader(pdf_path)
number_of_pages = len(reader.pages)

text = ""
for i in range(1, number_of_pages):
    text = text + "\n\n" + (reader.pages[i].extract_text())


# 2. Split into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=chunk_size,
    chunk_overlap=chunk_overlap
)
chunks = text_splitter.split_text(text)

print(f"Settings -> chunk_size: {chunk_size} | chunk_overlap: {chunk_overlap} | top_k: {top_k}")
print(f"Total Chunks Created from PDF: {len(chunks)}\n")


# 3. Create Vector Store & Retrieve Top-K Chunks
embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview")
vectorstores = FAISS.from_texts(chunks, embeddings)

docs = vectorstores.similarity_search(question, k=top_k)

print(f"================ TOP {len(docs)} RETRIEVED CHUNKS ================")
print(f"Search Query: {question}\n")
for i, doc in enumerate(docs, start=1):
    print(f"--- Retrieved Chunk {i} (Length: {len(doc.page_content)} chars) ---")
    print(doc.page_content, "\n")

