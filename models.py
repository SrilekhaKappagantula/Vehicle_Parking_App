from datetime import datetime, timezone
from database import db


class Users(db.Model):
    __tablename__="users"
    user_id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    Username=db.Column(db.String(),unique=True,nullable=False)
    Password=db.Column(db.String(),nullable=False)
    Full_Name=db.Column(db.String(),nullable=False)
    Email=db.Column(db.String(),nullable=False)
    Address=db.Column(db.String(),nullable=False)
    Pincode=db.Column(db.Integer,nullable=False)
    User_Type=db.Column(db.String(),default="General")
    
class Parking_Lot(db.Model):
    __tablename__ = 'parking_lot'
    lot_id=db.Column(db.Integer,primary_key=True)
    Prime_Locationname=db.Column(db.String(),nullable=False)
    Address=db.Column(db.String(),nullable=False)
    Pincode=db.Column(db.Integer,nullable=False)
    Price_Perhour=db.Column(db.Integer,nullable=False)
    Maximum_spots=db.Column(db.Integer,nullable=False) 
    
class Parking_Spot(db.Model):
    __tablename__ = 'parking_spot'
    spot_id=db.Column(db.Integer,primary_key=True)
    lot_id=db.Column(db.Integer,db.ForeignKey('parking_lot.lot_id'),nullable=False)
    status=db.Column(db.String,default="A",nullable=False)

class Reserve_Parking_Spot(db.Model):
    __tablename__ = 'reserve_parking_spot'
    rspot_id=db.Column(db.Integer,primary_key=True)
    lot_id=db.Column(db.Integer,db.ForeignKey('parking_lot.lot_id'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('users.user_id'),nullable=False)
    location=db.Column(db.String(),nullable=False)
    vehicle_no=db.Column(db.Integer,unique=True,nullable=False)
    Parking_Timestamp=db.Column(db.DateTime,default=datetime.now(timezone.utc),nullable=False)
    pcost_perunittime=db.Column(db.Integer,default=datetime.now(timezone.utc),nullable=False)
    
class parkedout_users(db.Model):
    __tablename__ = 'parkedout_users'
    spot_id=db.Column(db.Integer,primary_key=True)
    lot_id=db.Column(db.Integer,db.ForeignKey('parking_lot.lot_id'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('users.user_id'),nullable=False)
    location=db.Column(db.String(),nullable=False)
    ParkingTime=db.Column(db.DateTime,nullable=False)
    ReleasingTime=db.Column(db.DateTime,nullable=False)
    TotalCost=db.Column(db.Integer,nullable=False)
    vehicle_no=db.Column(db.Integer,unique=True,nullable=False)
    
    
