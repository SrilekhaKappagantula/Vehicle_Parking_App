from werkzeug.security import check_password_hash
from sqlalchemy import func
from flask import Flask, render_template, redirect, request, flash, url_for, session
from flask import current_app as app #if you directly import app> circular
#current _app refers to app object that we created.
from models import *

@app.route('/',methods=["GET","POST"])
def welcome():
    return render_template("welcomepage.html")

@app.route('/login',methods=["GET","POST"])
def login():
    if request.method=="POST":
        username=request.form["username"].strip()
        pwd=request.form.get("password").strip()
        this_user=Users.query.filter_by(Username=username).first()#lhs-table attribute, rhs-form data
        if this_user:
            if this_user.Password==pwd or check_password_hash(this_user.Password,pwd):
                if this_user.User_Type=="Admin":
                    session["user_id"] = this_user.user_id
                    return redirect(url_for("admin_dashboard"))
                else:
                    session["user_id"] = this_user.user_id
                    return redirect(url_for("user_dashboard"))
            else:
                return "Incorrect Login Credentials"
        else:
            return "User Does not Exist"
    return render_template("login.html")

@app.route('/register',methods=["GET","POST"])
def register():
    if request.method=="POST":
        username=request.form["username"]
        password=request.form["password"]
        fullname=request.form["fullname"]
        emailid=request.form["emailid"]
        address=request.form["address"]
        pincode=request.form["pincode"]
        user=Users(Username=username,Password=password,Full_Name=fullname,Email=emailid,Address=address,PinCode=pincode)
        user_name=Users.query.filter_by(Username=username).first()
        email_id=Users.query.filter_by(Email=emailid).first()
        if user_name or email_id:
            return "User Already exists!"
        else:
            db.session.add(user)
            db.session.commit()
        return "Registered successfully!"
    return render_template("register.html")

from flask import session, redirect, url_for

@app.route('/user_dashboard', methods=["GET", "POST"])
def user_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']


    recent_parking_history = parkedout_users.query.filter_by(user_id=user_id).all()


    reserved_spots = db.session.query(Reserve_Parking_Spot, Parking_Lot).\
        join(Parking_Lot, Reserve_Parking_Spot.lot_id == Parking_Lot.lot_id).\
        filter(Reserve_Parking_Spot.user_id == user_id).all()

    parking_lots = Parking_Lot.query.all()
    parking_spots = Parking_Spot.query.all()


    search_item = request.args.get("search")
    search_loc = []
    message = ""

    if search_item:
        search_loc = Parking_Lot.query.filter(
            (Parking_Lot.Address.ilike(f"%{search_item}%")) |
            (db.cast(Parking_Lot.Pincode, db.String).ilike(f"%{search_item}%"))
        ).all()
        if not search_loc:
            message = f"No results found for '{search_item}'"

    return render_template("user_dashboard.html",
                           p_lots=parking_lots,
                           p_spots=parking_spots,
                           history=recent_parking_history,
                           reserved_spots=reserved_spots,
                           search_loc=search_loc,
                           search_item=search_item,
                           message=message)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('welcome'))

@app.route("/release_spot/<int:rspot_id>", methods=["GET", "POST"])
def release_spot(rspot_id):
    rspot = Reserve_Parking_Spot.query.get(rspot_id)
    if not rspot:
        return "Reserved parking spot not found."

    if request.method == "POST":
        db.session.delete(rspot)
        db.session.commit()
        flash("Parking spot released successfully.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("release_spot.html", rspot=rspot)

@app.route("/summary_users")
def summary_users():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    # Query: group by lot_id and get count, last used timestamp
    from sqlalchemy import func, desc

    usage_summary = (
        db.session.query(
            Parking_Lot.Prime_Locationname,
            Parking_Lot.Address,
            func.count(parkedout_users.spot_id).label("usage_count"),
            func.max(parkedout_users.Time).label("last_used")
        )
        .join(Parking_Lot, Parking_Lot.lot_id == parkedout_users.lot_id)
        .filter(parkedout_users.user_id == user_id)
        .group_by(parkedout_users.lot_id)
        .order_by(desc("last_used"))
        .all()
    )

    return render_template("summary_users.html", usage_summary=usage_summary)


@app.route('/search_users', methods=['GET', 'POST'])
def search_users():
    lots = []
    query = ""

    if request.method == 'POST':
        query = request.form.get('search').strip()
        matched_lots = Parking_Lot.query.filter(
            (Parking_Lot.Address.ilike(f"%{query}%")) |
            (Parking_Lot.Prime_Locationname.ilike(f"%{query}%")) |
            (db.cast(Parking_Lot.Pincode, db.String).ilike(f"%{query}%"))
        ).all()

        for lot in matched_lots:
            occupied = Reserve_Parking_Spot.query.filter_by(lot_id=lot.lot_id).count()
            totalspots = Parking_Spot.query.filter_by(lot_id=lot.lot_id).count()
            available = totalspots - occupied
            lots.append({
                "id": lot.lot_id,
                "address": lot.Address,
                "available": available
            })

    return render_template("search_users.html", lots=lots, query=query)

@app.route("/book_spot/<int:lot_id>", methods=["GET", "POST"])
def book_spot(lot_id):
    lot = Parking_Lot.query.get(lot_id)
    user_id= session["user_id"]
    if not lot:
        return "Parking lot not found."

    available_spot = Parking_Spot.query.filter_by(lot_id=lot_id, status="A").first()
    if not available_spot:
        return "No available parking spots in this lot."

    if request.method == "POST":
        vehicle_no = request.form["vehicleno"]
        date = request.form["date"]
        parkingtime = request.form["parkingtime"]
        location = request.form["location"]
        user_id = request.form["user_id"]

        if not vehicle_no or not location or not date or not parkingtime:
            return "All fields are mandatory!"
        
        available_spot.status = "O"
        db.session.commit()
        
        rspot = Reserve_Parking_Spot(
            rspot_id=available_spot.spot_id,
            user_id=user_id,
            lot_id=lot.lot_id,
            location=location,
            Date=date,
            Time=parkingtime,
            vehicle_no=vehicle_no,
        )

        db.session.add(rspot)
        db.session.commit()

        return redirect(url_for("user_dashboard"))

    return render_template("book_spot.html", lot=lot, spot=available_spot,user_id=user_id)



    
@app.route("/admin_dashboard",methods=["GET","POST"])
def admin_dashboard():
    p_lots=Parking_Lot.query.all()
    p_spots=Parking_Spot.query.all()
    return render_template("admin_dashboard.html",p_lots=p_lots,p_spots=p_spots)

@app.route("/registered_users",methods=["GET","POST"])
def registered_users():
    users=Users.query.filter_by(User_Type="General").all()
    return render_template("registered_users.html",users=users)

@app.route("/search_admin", methods=["GET"])
def search_lots():
    search_by = request.args.get("search_by")
    query = request.args.get("query")

    results = []
    if search_by == "location":
        lots = Parking_Lot.query.filter(Parking_Lot.Prime_Locationname.ilike(f"%{query}%")).all()
    elif search_by == "user_id":
        lots = db.session.query(Parking_Lot).join(Parking_Spot).join(Reserve_Parking_Spot).filter(
            Reserve_Parking_Spot.user_id == query
        ).distinct().all()
    elif search_by == "spot_id":
        lots = db.session.query(Parking_Lot).join(Parking_Spot).filter(Parking_Spot.spot_id == query).distinct().all()
    else:
        lots = []

    for lot in lots:
        spots = Parking_Spot.query.filter_by(lot_id=lot.lot_id).all()
        occupied = Reserve_Parking_Spot.query.filter_by(lot_id=lot.lot_id).count()
        results.append({
            "lot_id": lot.lot_id,
            "max": lot.Maximum_spots,
            "occupied": occupied,
            "spots": [{"status": s.status} for s in spots]
        })

    return render_template("search_admin.html", results=results, query=query)

from flask import render_template
from sqlalchemy import func
from models import db, Parking_Lot, Reserve_Parking_Spot

@app.route("/summary_admin", methods=["GET"])
def summary_admin():

    revenue_data = db.session.query(
        Parking_Lot.Prime_Locationname,
        func.sum(Reserve_Parking_Spot.pcost_perunittime)
    ).join(Reserve_Parking_Spot, Parking_Lot.lot_id == Reserve_Parking_Spot.lot_id) \
     .group_by(Parking_Lot.Prime_Locationname).all()


    occupancy_data = db.session.query(
        Parking_Lot.Prime_Locationname,
        func.count(Reserve_Parking_Spot.rspot_id)
    ).join(Reserve_Parking_Spot, Parking_Lot.lot_id == Reserve_Parking_Spot.lot_id) \
     .group_by(Parking_Lot.Prime_Locationname, Parking_Lot.Maximum_spots).all()


    total_spots_data = db.session.query(
        Parking_Lot.Prime_Locationname,
        Parking_Lot.Maximum_spots).all()

    total_spots_dict = dict(total_spots_data)
    occupied_dict = dict(occupancy_data)

    lots = list(total_spots_dict.keys())
    occupied = [occupied_dict.get(lot, 0) for lot in lots]
    available = [total_spots_dict[lot] - occupied_dict.get(lot, 0) for lot in lots]


    revenue_lots = [row[0] for row in revenue_data]
    revenue = [float(row[1]) if row[1] else 0 for row in revenue_data]

    return render_template("summary_admin.html",
                           lots=lots,
                           occupied=occupied,
                           available=available,
                           revenue_lots=revenue_lots,
                           revenue=revenue)


@app.route("/edit_profile",methods=["GET","POST"])
def edit_profile():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        fullname = request.form["fullname"]
        emailid = request.form["emailid"]
        address = request.form["address"]
        pincode = request.form["pincode"]
        
        if not username or not password or not fullname or not emailid or not address or not pincode:
            return "All fields are mandatory!"
        user = Users.query.filter_by(Username=username).first()
        if user:
            user.Username = username
            user.Password = password
            user.Full_Name = fullname
            user.Email = emailid
            user.Address = address
            user.PinCode = pincode
            db.session.commit()
            return redirect("/admin_dashboard")
        else:
            return "User not found!"
    return render_template("edit_profile.html")

@app.route("/viewordelete_spot/<int:spot_id>/<string:status>",methods=["GET","POST"])
def viewordelete_spot(spot_id=None, status=None):
    p_spot=Parking_Spot.query.get(spot_id)
    status=Parking_Spot.query.get(status)
    return render_template("viewordelete_spot.html",p_spot=p_spot,status=status)

@app.route('/delete_spot/<int:spot_id>')
def delete_spot(spot_id):
    spot=Parking_Spot.query.get(spot_id)
    db.session.delete(spot)
    db.session.commit()
    return redirect('/admin_dashboard')


@app.route("/display_rspot/<spot_id>", methods=["GET", "POST"])
def display_rspot(spot_id):
    print(f"Received spot_id: {spot_id}")
    rspot = Reserve_Parking_Spot.query.filter_by(rspot_id=str(spot_id)).first()
    if not rspot:
        return "No reserved parking spot found with this ID."
    return render_template("display_rspot.html",rspot=rspot)

@app.route("/add_lot",methods=["GET","POST"])
def add_lot():
    if request.method == "POST":
        prime_locationname = request.form["loc_name"]
        address = request.form["address"]
        pincode = request.form["pincode"]
        price_perhour = request.form["price_perhour"]
        max_spots = request.form["max_spots"]
        
        if not prime_locationname or not address or not pincode or not price_perhour or not max_spots:
            return "All fields are mandatory!"
        
        existing_lot = Parking_Lot.query.filter_by(Prime_Locationname=prime_locationname, Address=address).first()
        if existing_lot:
            return "A lot with this location and address already exists!"
        
        new_lot = Parking_Lot(Prime_Locationname=prime_locationname, Address=address, Pincode=pincode,
                              Price_Perhour=price_perhour, Maximum_spots=max_spots)
        db.session.add(new_lot)
        db.session.commit()
        pspots= Parking_Spot.query.filter_by(lot_id=new_lot.lot_id).all()
        if not pspots:
            for i in range(1,int(max_spots)+1):
                newspot= Parking_Spot(spot_id=str(new_lot.lot_id)+str(i),lot_id=new_lot.lot_id, status="A")
                db.session.add(newspot)
                db.session.commit()
        return redirect("/admin_dashboard")
    return render_template("add_lot.html")

@app.route("/edit_lot",methods=["GET","POST"])
def edit_lot():
    p_lots=Parking_Lot.query.filter_by().all()
    p_spots=Parking_Spot.query.filter_by().all()
    if request.method=="POST":
        lot_id=request.form["lot_id"]
        prime_locationname=request.form["loc_name"]
        address=request.form["address"]
        pin_code=request.form["pin_code"]
        price_perhour=request.form["price_perhour"]
        max_spots=request.form["max_spots"]
        status=request.form["status"]
        if not lot_id or not prime_locationname or not address or not pin_code or not price_perhour or not max_spots or not status:
            return "All fields are mandatory!"
        lot=Parking_Lot.query.filter_by(lot_id=lot_id).first()
        if lot:
            lot.Prime_Locationname=prime_locationname
            lot.Address=address
            lot.PinCode=pin_code
            lot.Price_Per_Hour=price_perhour
            lot.Max_Spots=max_spots
            db.session.commit()
            return redirect("/admin_dashboard")
    return render_template("edit_lot.html",p_lots=p_lots,p_spots=p_spots)


'''if request.method == "POST":
        search_item = request.form["search"].strip()
        search_loc = Parking_Lot.query.filter_by(Prime_Locationname=search_item).all()

        if search_loc:
            search_spot = Parking_Spot.query.filter_by(lot_id=search_loc.lot_id).all()
            if not search_spot:
                message = "No parking spots available in this location."
        else:
            message = "No parking lots found for this location."
    else:
        search_item = request.args.get("search", "").strip()
        if search_item:
            search_loc = Parking_Lot.query.filter_by(Prime_Locationname=search_item).first()
            if search_loc:
                search_spot = Parking_Spot.query.filter_by(lot_id=search_loc.lot_id).all()
                if not search_spot:
                    message = "No parking spots available in this location."
            else:
                message = "No parking lots found for this location."
    return render_template(
        "user_dashboard.html",
        search_loc=search_loc,
        search_spot=search_spot,
        search_item=search_item,
        message=message
        )'''
