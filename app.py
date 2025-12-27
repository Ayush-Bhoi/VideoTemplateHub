from flask import Flask,render_template,redirect,request,session,jsonify
import pymysql
import os

app = Flask(__name__)

conn = pymysql.connect(host='localhost',user='root',password='',database='tempflow')
cursor = conn.cursor()

app.secret_key = 'your secret key'
CategoryImage='static/CategoryImage'
FileUpload = 'static/FileUpload'
TemplateVideos = 'static/TemplateVideos'

#Home Page
@app.route('/')
def index():
    sql = "SELECT  a.template_id, b.name AS category_name, a.name AS template_name, a.video, a.description, a.price FROM templates a JOIN category b ON a.cate_id = b.cate_id WHERE a.status = 0 ORDER BY a.template_id DESC LIMIT 3"
    cursor.execute(sql)
    templates = cursor.fetchall()
    sql = "SELECT cate_id,name,image FROM category ORDER BY cate_id LIMIT 3"
    cursor.execute(sql)
    categories = cursor.fetchall()
    sql = "SELECT b.name,a.description FROM feedback a JOIN user b ON a.user_id = b.user_id  ORDER BY feedback_id DESC LIMIT 3"
    cursor.execute(sql)
    feedback = cursor.fetchall()
    return render_template('user/index.html',templates = templates , categories = categories,feedback=feedback , title="PixLier Home")

#Category Page
@app.route('/category')
def category():
    sql = "SELECT cate_id,name,image FROM category ORDER BY cate_id"
    cursor.execute(sql)
    categories = cursor.fetchall()
    return render_template('user/category.html' , categories = categories , title="Cetegories")

#Template Page
@app.route('/template')
def template():
    sql = "SELECT  a.template_id, b.name AS category_name, a.name AS template_name, a.video, a.description, a.price FROM templates a JOIN category b ON a.cate_id = b.cate_id WHERE a.status = 0 ORDER BY a.template_id DESC"
    cursor.execute(sql)
    templates = cursor.fetchall()
    return render_template('user/template.html' , templates = templates, title="Preset Templates")

#Category Template Page
@app.route('/catetemplate/<int:id>')
def catetemplate(id):
    sql = "SELECT  a.template_id, b.name AS category_name, a.name AS template_name, a.video, a.description, a.price FROM templates a JOIN category b ON a.cate_id = b.cate_id WHERE a.status = 0 AND a.cate_id = %s ORDER BY a.template_id DESC"
    cursor.execute(sql,(id))
    templates = cursor.fetchall()
    return render_template('user/cate_template.html' , templates = templates, title="Templates")

#Template Detail Page
@app.route('/templatedetail/<int:id>')
def templatedetail(id):
    # Fetch template details
    sql = """
        SELECT a.template_id, 
               b.name AS category_name, 
               a.name AS template_name, 
               a.video, 
               a.description, 
               a.price ,
               a.file_upload
        FROM templates a 
        JOIN category b ON a.cate_id = b.cate_id 
        WHERE a.template_id = %s AND a.status = 0
    """
    val = (id,)
    cursor.execute(sql, val)
    template = cursor.fetchone()

    # Check if the user has purchased this template
    purchased = False
    if 'user_id' in session:
        cursor.execute(
            "SELECT 1 FROM payment_master WHERE user_id = %s AND template_id = %s",
            (session['user_id'], id)
        )
        purchased = cursor.fetchone() is not None

    return render_template('user/detail.html', template=template, purchased=purchased, title="Template Detail")

#Feedback Page And Function
@app.route('/feedback',methods = ['POST','GET'])
def feedback(): 
    if request.method == "POST":
        id = request.form['id']
        description = request.form['description']
        sql = "INSERT INTO feedback (user_id , description ) VALUES (%s,%s)"
        val = (id,description)
        cursor.execute(sql,val)
        conn.commit()
        return redirect('/')
    return render_template('user/feedback.html', title="Feedback")

#Login Page And Function
@app.route('/login', methods=['POST', 'GET'])
def login():
    msg = None  # default message
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        # Check active user (status = 0 means active)
        sql = "SELECT user_id, name, contect, status FROM user WHERE email = %s AND password = %s"
        val = (email, password)
        cursor.execute(sql, val)
        data = cursor.fetchone()

        if data:
            if data[3] == 0:  # active
                session['user_id'] = data[0]
                session['uname'] = data[1]
                session['ucontect'] = data[2]
                return redirect('/')
            else:
                msg = "❌ User is blocked. Contact support."
        else:
            # Check Admin
            sql = "SELECT admin_id, name FROM admin WHERE email = %s AND password = %s"
            val = (email, password)
            cursor.execute(sql, val)
            data = cursor.fetchone()

            if data:
                session['admin_id'] = data[0]
                session['name'] = data[1]
                return redirect('/admindashboard')
            else:
                msg = "⚠️ Invalid email or password."

    return render_template('login.html', msg=msg , title="Login")

#Register Page And Function
@app.route('/register',methods = ['POST','GET'])
def register():
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        contect = request.form['contect']
        password = request.form['password']
        sql = "INSERT INTO user(name,email,contect,password) VALUES (%s,%s,%s,%s)"
        val = (name,email,contect,password)
        cursor.execute(sql,val)
        conn.commit()
        return redirect('/login')
    return render_template('register.html', title="Register")

#Logout Funtion
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('uname', None)
    session.pop('admin_id', None)
    session.pop('name', None)
    return redirect('/')

#Save Payment Data Function  
@app.route("/payment/save", methods=["POST"])
def save_payment():
    data = request.get_json()

    sql = """
        INSERT INTO payment_master 
        (template_id, payment_id, amount, status, user_id) 
        VALUES (%s, %s, %s, %s, %s)
    """
    val = (
        data.get("template_id"),
        data.get("payment_id"),
        float(data.get("amount")) / 100,  # paise → rupees
        "success",
        session.get("user_id")
    )
    cursor.execute(sql, val)
    conn.commit()

    return jsonify({"status": "ok"})

#Purchased History Page
@app.route('/history')
def history():
    id = session.get('user_id')
    sql = """SELECT 
    b.name AS user_name,
    b.email,
    c.name AS template_name,
    c.video,
    a.created_at,
    a.amount,
    c.file_upload
    FROM payment_master a
    JOIN user b ON a.user_id = b.user_id
    JOIN templates c ON a.template_id = c.template_id 
    WHERE a.user_id = %s
    ORDER BY a.id DESC
    """
    val=(id,)
    cursor.execute(sql,val)
    purchases = cursor.fetchall()
    return render_template('user/history.html',purchases = purchases, title="Purchased History")





################# Admin #################
@app.route('/admindashboard')
def admindashboard():
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT COUNT(*) FROM templates"
    cursor.execute(sql)
    template = cursor.fetchone()[0]
    sql = "SELECT COUNT(*) FROM user"
    cursor.execute(sql)
    user = cursor.fetchone()[0]
    sql = "SELECT COUNT(*) FROM payment_master"
    cursor.execute(sql)
    purchase = cursor.fetchone()[0]
    sql = "SELECT COUNT(*) FROM feedback"
    cursor.execute(sql)
    feedback = cursor.fetchone()[0] 
    return render_template('admin/index.html',template=template,user=user,purchase=purchase,feedback=feedback, title="Dashboard")

#Category Master Page
@app.route('/categorymaster')
def categorymaster():
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT cate_id,name,image FROM category ORDER BY cate_id DESC"
    cursor.execute(sql)
    categories = cursor.fetchall()
    return render_template('admin/CategoryMaster.html' , categories = categories, title="Cetegory Master")

#Add Category Function
@app.route('/addcategory',methods=['POST'])
def addcategory():
    name = request.form['name']
    image = request.files['image']
    image_path = os.path.join(CategoryImage , image.filename)
    image.save(image_path)
    sql = "INSERT INTO category (name,image) VALUES (%s,%s)"
    val = (name,image_path)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('categorymaster')

#Edit Category Page
@app.route('/editcategorypage/<int:id>')
def editcategorypage(id):
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT cate_id,name,image FROM category WHERE cate_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    category = cursor.fetchone()
    return render_template('admin/EditCategory.html' , category = category, title="Edit Cetegory")

#Edit Category Functions
@app.route('/editcategory',methods=['POST'])
def editcategory():
    id = request.form['id']
    name = request.form['name']
    image = request.files['image']
    if image.filename:
        image_path = os.path.join(CategoryImage , image.filename)
        image.save(image_path)
        sql = "SELECT image FROM category WHERE cate_id = %s"
        val = (id,)
        cursor.execute(sql,val)
        old_img = cursor.fetchone()[0]
        os.remove(old_img)
        sql = "UPDATE category SET name = %s ,image = %s WHERE cate_id = %s"
        val = (name,image_path,id)
    else:
        sql = "UPDATE category SET name = %s WHERE cate_id = %s"
        val = (name,id)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('categorymaster')

#Delete Category Function
@app.route('/deletecategory/<int:id>')
def deletecategory(id):
    sql = "SELECT image FROM category WHERE cate_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    old_img = cursor.fetchone()[0]
    os.remove(old_img)
    sql = "DELETE FROM category WHERE cate_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('/categorymaster')

#Template Master Page
@app.route('/templatemaster')
def templatemaster():
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT cate_id , name FROM category ORDER BY cate_id DESC"
    cursor.execute(sql)
    categories = cursor.fetchall()
    sql = "SELECT  a.template_id, b.name AS category_name, a.name AS template_name, a.video, a.description, a.price, a.status FROM templates a JOIN category b ON a.cate_id = b.cate_id;"
    cursor.execute(sql)
    templates = cursor.fetchall()
    return render_template('admin/TemplateMaster.html' , categories = categories , templates = templates, title="Template Master")

#Add Template Function
@app.route('/addtemplate' , methods=['POST'])
def addtemplate():
    cate_id = request.form['category_id']
    name = request.form['name']
    description = request.form['description']
    price = request.form['price']
    status = request.form['status']
    video = request.files['video']
    video_path = os.path.join(TemplateVideos,video.filename)
    video.save(video_path)
    fileu = request.files['file']
    fileu_path = os.path.join(FileUpload,fileu.filename)
    fileu.save(fileu_path)
    sql = "INSERT INTO templates (cate_id,name,video,file_upload,description,price,status) VALUES (%s,%s,%s,%s,%s,%s,%s)"
    val = (cate_id,name,video_path,fileu_path,description,price,status)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('templatemaster')

#Active Inactive Templates Function
@app.route('/activeinactivetemplate/<int:id>')
def activeinactivetemplate(id):
    sql = "SELECT status FROM templates WHERE template_id = %s"
    cursor.execute(sql,(id,))
    users = cursor.fetchone()[0]
    if users == 0 :
        sql = "UPDATE templates SET status = 1 WHERE template_id = %s"
        cursor.execute(sql,(id,))
    else:
        sql = "UPDATE templates SET status = 0 WHERE template_id = %s"
        cursor.execute(sql,(id,))
    conn.commit()
    return redirect('/templatemaster')

#Delete Template Function
@app.route('/deletetemplates/<int:id>')
def deletetemplates(id):
    sql = "SELECT video FROM templates WHERE template_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    old_vid = cursor.fetchone()[0]
    os.remove(old_vid)
    sql = "DELETE FROM templates WHERE template_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('/templatemaster')

#Edit Template Page
@app.route('/edittemplatepage/<int:id>')
def edittemplatepage(id):
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT cate_id , name FROM category ORDER BY cate_id DESC"
    cursor.execute(sql)
    categories = cursor.fetchall()
    sql = "SELECT template_id, cate_id, name, video, description, price, status,file_upload FROM templates WHERE template_id = %s"
    cursor.execute(sql,(id))
    template = cursor.fetchone()
    return render_template('admin/EditTemplate.html' , categories = categories , template = template, title="Edit Templates")

#Edit Template Function
@app.route('/edittemplate', methods=['POST'])
def edittemplate():
    id = request.form['id']
    cate_id = request.form['category_id']
    name = request.form['name']
    description = request.form['description']
    price = request.form['price']
    status = request.form['status']

    video = request.files.get('video')
    fileu = request.files.get('file')

    # Get old paths
    cursor.execute("SELECT video, file_upload FROM templates WHERE template_id=%s", (id,))
    old_video, old_file = cursor.fetchone()

    video_path = old_video
    fileu_path = old_file

    # Replace video if uploaded
    if video and video.filename:
        if old_video and os.path.exists(old_video):
            os.remove(old_video)
        video_path = os.path.join(TemplateVideos, video.filename)
        video.save(video_path)
    elif not old_video:  
        video_path = None  # no old, no new → store NULL

    # Replace file if uploaded
    if fileu and fileu.filename:
        if old_file and os.path.exists(old_file):
            os.remove(old_file)
        fileu_path = os.path.join(FileUpload, fileu.filename)
        fileu.save(fileu_path)
    elif not old_file:  
        fileu_path = None  # no old, no new → store NULL

    # Update in all cases
    sql = """UPDATE templates 
             SET cate_id=%s, name=%s, video=%s, file_upload=%s,
                 description=%s, price=%s, status=%s 
             WHERE template_id=%s"""
    val = (cate_id, name, video_path, fileu_path, description, price, status, id)

    cursor.execute(sql, val)
    conn.commit()
    return redirect('templatemaster')

#User Master Page
@app.route('/usermaster')
def usermaster():
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT user_id , name , email ,contect , status FROM user"
    cursor.execute(sql)
    users = cursor.fetchall()
    return render_template('admin/UsersMaster.html' , users = users, title="User Master")

#Block Unblock User Function
@app.route('/blockublockuser/<int:id>')
def blockublockuser(id):
    sql = "SELECT status FROM user WHERE user_id = %s"
    cursor.execute(sql,(id,))
    users = cursor.fetchone()[0]
    if users == 0 :
        sql = "UPDATE user SET status = 1 WHERE user_id = %s"
        cursor.execute(sql,(id,))
    else:
        sql = "UPDATE user SET status = 0 WHERE user_id = %s"
        cursor.execute(sql,(id,))
    conn.commit()
    return redirect('/usermaster')

#Delete User Function
@app.route('/deleteuser/<int:id>')
def deleteuser(id):
    sql = "DELETE FROM user WHERE user_id = %s"
    val = (id,)
    cursor.execute(sql,val)
    conn.commit()
    return redirect('/usermaster')

#Purchased Master Page
@app.route('/purchasedmaster')
def purchasedmaster():
    if not session.get('admin_id'):
        return redirect('login')
    sql = """SELECT 
    b.name AS user_name,
    b.email,
    c.name AS template_name,
    a.created_at
    FROM payment_master a
    JOIN user b ON a.user_id = b.user_id
    JOIN templates c ON a.template_id = c.template_id;
    """
    cursor.execute(sql)
    purchase = cursor.fetchall()
    return render_template('admin/PurchasedMaster.html',purchase=purchase, title="Purchase Master")

#Feedback Master Page
@app.route('/feedbackmaster')
def feedbackmaster():
    if not session.get('admin_id'):
        return redirect('login')
    sql = "SELECT b.name,a.description,a.date FROM feedback a JOIN user b ON a.user_id = b.user_id"
    cursor.execute(sql)
    feedbacks = cursor.fetchall()
    return render_template('admin/FeedbackMaster.html' , feedbacks = feedbacks, title="Feedback Master")


if __name__ == "__main__":
    app.run(host="0.0.0.0" , port= 5000, debug=True ) 
