from flask import Flask, request, jsonify

app = Flask(__name__)

books_db = {}
next_id = 1

VALID_GENRES = ["SCI_FI","NOVEL","HISTORY","MANGA","ROMANCE","PROFESSIONAL"]


def get_and_validate_query_params():
    query_params = request.args

    author_filter = query_params.get('author')
    price_bigger = query_params.get('price-bigger-than')
    price_less = query_params.get('price-less-than')
    year_bigger = query_params.get('year-bigger-than')
    year_less = query_params.get('year-less-than')
    genres_filter = query_params.get('genres')

    numeric_params = [price_bigger, price_less, year_bigger, year_less]
    for val in numeric_params:
        if val is not None and not val.isdigit():
            raise ValueError("Invalid numeric data")

    if genres_filter:
        genres_list = genres_filter.split(',')
        for genre in genres_list:
            if genre not in VALID_GENRES:
                raise ValueError("Invalid genre")

    return {
        "author": author_filter,
        "price_bigger": price_bigger,
        "price_less": price_less,
        "year_bigger": year_bigger,
        "year_less": year_less,
        "genres": genres_filter
    }

def apply_book_filters(all_books, filters):
    filtered_books = list(all_books)

    if filters["author"]:
        result = []
        for book in filtered_books:
            if book['author'].lower() == filters["author"].lower():
                result.append(book)
        filtered_books = result

    if filters["price_bigger"]:
        result = []
        for book in filtered_books:
            if book['price'] >= int(filters["price_bigger"]):
                result.append(book)
        filtered_books = result

    if filters["price_less"]:
        result = []
        for book in filtered_books:
            if book['price'] <= int(filters["price_less"]):
                result.append(book)
        filtered_books = result

    if filters["year_bigger"]:
        result = []
        for book in filtered_books:
            if book['year'] >= int(filters["year_bigger"]):
                result.append(book)
        filtered_books = result

    if filters["year_less"]:
        result = []
        for book in filtered_books:
            if book['year'] <= int(filters["year_less"]):
                result.append(book)
        filtered_books = result

    if filters["genres"]:
        genres_list = filters["genres"].split(',')
        result = []
        for book in filtered_books:
            for genre in book['genres']:
                if genre in genres_list:
                    result.append(book)
                    break
        filtered_books = result

    return filtered_books


@app.route('/books/health', methods = ['GET'])
def health_check():
    result = 'OK'
    return result, 200


@app.route('/book', methods = ['POST'])
def create_new_book():

    global next_id

    body = request.get_json()
    title = body.get('title', '')
    author = body.get('author', '')
    year = body.get('year', 0)
    price = body.get('price', 0)
    genres = body.get('genres', [])

    for book in books_db.values():
        if book['title'].lower() == title.lower():
            error_msg = f"Error: Book with the title [{title}] already exists in the system"
            return jsonify({"errorMessage": error_msg}), 409

    if year < 1940 or year > 2100:
        error_msg = f"Error: Can’t create new Book that its year [{year}] is not in the accepted range [1940 -> 2100]"
        return jsonify({"errorMessage": error_msg}), 409

    if price <= 0:
        error_msg = "Error: Can’t create new Book with negative price"
        return jsonify({"errorMessage": error_msg}), 409


    new_book_id = next_id

    new_book = {
                "id": new_book_id,
                "title": title,
                "author": author,
                "year": year,
                "price": price,
                "genres": genres
                }

    books_db[new_book_id] = new_book

    next_id += 1

    return jsonify({"result": new_book_id}), 200


@app.route('/books/total', methods = ['GET'])
def books_total():
    try:
        filters = get_and_validate_query_params()
    except ValueError:
        return "", 400

    filtered_books = apply_book_filters(books_db.values(), filters)

    return jsonify({"result": len(filtered_books)}), 200

@app.route('/books', methods = ['GET'])
def books_data():
    try:
        filters = get_and_validate_query_params()
    except ValueError:
        return "", 400

    filtered_books = apply_book_filters(books_db.values(), filters)
    filtered_books.sort(key=lambda book: book['title'].lower())

    return jsonify({"result": filtered_books}), 200

@app.route('/book', methods = ['GET'])
def single_book_data():
    book_id_str = request.args.get('id')

    if not book_id_str or not book_id_str.isdigit():
        error_msg = f"Error: no such Book with id {book_id_str}"
        return jsonify({"errorMessage": error_msg}), 404

    book_id = int(book_id_str)

    if book_id not in books_db:
        error_msg = f"Error: no such Book with id {book_id}"
        return jsonify({"errorMessage": error_msg}), 404

    result = books_db[book_id]
    return jsonify({"result": result}), 200

@app.route('/book', methods = ['PUT'])
def update_book_price():
    book_id_str = request.args.get('id')
    price_str = request.args.get('price')

    if not book_id_str or not book_id_str.isdigit():
        error_msg = f"Error: no such Book with id {book_id_str}"
        return jsonify({"errorMessage": error_msg}), 404

    book_id = int(book_id_str)

    if book_id not in books_db:
        error_msg = f"Error: no such Book with id {book_id}"
        return jsonify({"errorMessage": error_msg}), 404

    if not price_str or not price_str.isdigit() or int(price_str) <= 0:
        error_msg = f"Error: price update for Book [{book_id_str}] must be a positive integer"
        return jsonify({"errorMessage": error_msg}), 409

    price = int(price_str)
    old_price = books_db[book_id]['price']
    books_db[book_id]['price'] = price

    return jsonify({"result": old_price}), 200

@app.route('/book', methods = ['DELETE'])
def delete_book():
    book_id_str = request.args.get('id')

    if not book_id_str or not book_id_str.isdigit():
        error_msg = f"Error: no such book with id {book_id_str}"
        return jsonify({"errorMessage": error_msg}), 404

    book_id = int(book_id_str)

    if book_id not in books_db:
        error_msg = f"Error: no such book with id {book_id}"
        return jsonify({"errorMessage": error_msg}), 404

    del books_db[book_id]
    books_left = len(books_db)

    return jsonify({"result": books_left}), 200



if __name__ == '__main__': app.run(port=8574)