


# books = ["book a", "book b", "book c"]

books = []


book = {
    "name":"book A",
    "pages": 102,
    "rating": 4.5
}

book2 = {
    "name":"book B",
    "pages": 12,
    "rating": 4
}

book3 = {
    "name":"book c",
    "pages": 1,
    "rating": 5
}

books.append(book)
books.append(book2)
books.append(book3)

for i in range (len(books)):
    book = books[i]
    pages = book.get("pages")
    if pages > 10:
        print(book.get("name"))
