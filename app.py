from flask import Flask
from database import db
app=None

def create_app():
    app=Flask(__name__)
    app.secret_key = "your-very-secret-key"
    app.debug=True
    app.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///vehicle_parking_app.sqlite3"
    db.init_app(app)
    app.app_context().push()
    return app
    
app=create_app()
from controllers import *


if __name__ =='__main__':
    '''db.create_all()
    user1=Users(user_id=1,Email="shreya@gmail.com",Full_Name="Shreya_Gupta",Address="Hyderabad",PinCode=500077)
    db.session.add(user1)
    db.session.commit()
    exit()
    user3=Users(user_id=3,Email="karnsharma@gmail.com",Full_Name="Karn Sharma",Address="Mumbai",PinCode=400321)
    db.session.add(user3)
    db.session.commit()'''
    app.run()