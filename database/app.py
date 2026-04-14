#api 規格表
#/products            GET     讀取
#/products            POST    新增
#/products/<int:pid>  PUT     更新
#/products/<int:pid>  DELETE  刪除
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
from flask import send_from_directory
from werkzeug.utils import secure_filename



app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
#如果要給前端串接的話必須要加這個
CORS(app) 

# 確保資料夾存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
#起動時自動建立資料庫與資料表(如果尚未存在)
def init_db():    
    conn = sqlite3.connect('products.db')           #打開資料庫的門
    cursor = conn.cursor()                          #進行後拿起筆
    cursor.execute('''                              
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cat TEXT,
            nameEn TEXT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            badget TEXT,
            image TEXT    
        )
    ''')                                            #用筆寫/讀資料
    conn.commit()
    conn.close()

#只有在第一次建立時進行測試用
@app.route('/home')
def home():
    return jsonify({"message": "flask 啟用成功"})

#/products    POST    新增
@app.route('/products', methods=["POST"])
def add_products():
    try:
        data = request.get_json()   #外部丟進來的資料一定要是json格式，並存在data這一函數中
        if data is None:
            raise ValueError
    except Exception:              #例外處理
        return jsonify({"error":"傳送正確的json格式!"}), 400
    
    #取得外部傳進來的產品名稱與價格
    cat = data.get('cat')
    nameEn = data.get('nameEn')
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    badget = data.get('badget')
    image_path  = None

    #驗證是否有輸入名稱及價格
    if not name or not price:
        return jsonify({"error":"請提供產品名稱或價格"}), 400
    
    #驗證名稱為字串 價格為數字
    if cat is not None and not isinstance(cat, str):
        return jsonify({"error":"產品分類必須為字串"}), 400
    if nameEn is not None and not isinstance(nameEn, str):
        return jsonify({"error":"產品種類必須為字串"}), 400  
    if not isinstance(name, str):
        return jsonify({"error":"產品名稱必須為字串"}), 400
    if description is not None and not isinstance(description, str):
        return jsonify({"error":"產品描述必須為字串"}), 400    
    if not isinstance(price, (int, float)):
        return jsonify({"error":"產品價格必須為數字格式"}), 400
    if badget is not None and not isinstance(badget, str):
        return jsonify({"error":"badget 必須為字串"}), 400  
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_path = f"/uploads/{filename}"
    
    #連線資料庫(conn:連線)
    conn = sqlite3.connect("products.db")
    cursor = conn.cursor()

    #(把資料撈出來一筆一筆對)確認產品名稱是否已存在, (name,)參數最右邊加上","
    cursor.execute("SELECT name FROM products WHERE name = ?", (name,))      #從 products 資料表撈出 name 欄位,設定條件：name 等於某個值?,把變數 name 填入 ? 的位置
    existing_product = cursor.fetchone()  #回傳該筆資料
    if existing_product:
        conn.close()
        return jsonify({"error":"產品已存在，請使用其他名稱"}), 409

    

    #新增欄位
    cursor.execute("INSERT INTO products(cat, nameEn, name, description, price, badget, image) VALUES(?,?,?,?,?,?,?)", (cat, nameEn, name, description, price, badget, image_path))
    conn.commit()
    product_id = cursor.lastrowid
    conn.close()

    

    return jsonify(
        {
         "message": "新增產品成功", 
         "product": {"id": product_id, "cat":cat, "name":name, "description":description, "price":price, "badget":badget}         
        }
    )

# 提供圖片存取
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
#/products    GET    讀取
@app.route('/products', methods=["GET"])
def get_products():
    conn = sqlite3.connect('products.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products")
    rows = cursor.fetchall()
    conn.close()

    #將rows 轉成{} 目的是為了轉成json格式
    products = []
    for row in rows:
        product = {
            "id"           : row[0],
            "cat"          : row[1],
            "nameEn"       : row[2],
            "name"         : row[3],
            "description"  : row[4],
            "price"        : row[5],
            "badget"       : row[6],
            "image"        : row[7]
        }
        products.append(product)
    
    return jsonify({"message":"讀取資料成功", "products": products})

#/products/<int:pid>  PUT     更新
@app.route('/products/<int:pid>', methods=["PUT"])
def update_products(pid):
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error":"傳送正確的json格式"}), 400
    
    cat = data.get('cat', None)
    nameEn = data.get('nameEn', None)
    name = data.get("name", None)
    description = data.get('description', None)
    price = data.get("price", None) 
    badget = data.get('badget', None)   
    
    if not name or not price :
        return jsonify({"error": "請提供產品名稱或價格"}), 400
    
    #驗證名稱為字串、價格為數字
    if cat is not None and not isinstance(cat, str):
        return jsonify({"error":"產品分類必須為字串"}), 400
    if nameEn is not None and not isinstance(nameEn, str):
        return jsonify({"error":"產品種類必須為字串"}), 400  
    if not isinstance(name, str):
        return jsonify({"error":"產品名稱必須為字串"}), 400
    if description is not None and not isinstance(description, str):
        return jsonify({"error":"產品描述必須為字串"}), 400    
    if not isinstance(price, (int, float)):
        return jsonify({"error":"產品價格必須為數字格式"}), 400
    if badget is not None and not isinstance(badget, str):
        return jsonify({"error":"badget 必須為字串"}), 400  
    
    #連線資料庫，執行更新
    conn = sqlite3.connect("products.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET cat=?, nameEn=?, name=?, description=?, price=?, badget=? WHERE id=?", (cat, nameEn, name, description, price, badget, pid))
    affected = cursor.rowcount
    conn.commit()
    conn.close()

    if affected == 0:
        return jsonify({"error": "查無此產品，更新失敗"}), 404
    
    return jsonify({"message": "更新成功"}), 200

#/products/<int:pid>  DELETE  刪除
@app.route('/products/<int:pid>', methods=["DELETE"])
def delete_products(pid):
    try:
        conn = sqlite3.connect("products.db")
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE id = ?",(pid,))
        conn.commit()

        if cursor.rowcount > 0:            
            # 重新撈取所有產品回傳
            cursor.execute("SELECT * FROM products")
            rows = cursor.fetchall()            
            products = [{"id": r[0], "cat": r[1], "nameEn": r[2], "name": r[3], "description": r[4], "price": r[5], "badget": r[6], "image": r[7]} for r in rows]
            conn.close()

            return jsonify({"message": "刪除成功", "products": products})
        else:
            conn.close()
            return jsonify({"error": "查無此資料, 刪除失敗"}),404

    except Exception as e:
        return jsonify({"error": str(e)}), 500  
    


if __name__ == '__main__':
    init_db()
    print("SQLite 資料庫初始化")
    app.run(debug=True)
    