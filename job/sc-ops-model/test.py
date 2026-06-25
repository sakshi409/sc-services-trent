import os
import json
import psycopg2
import codecs
import pandas as pd

project = "sc-primaryworkspace"
bucket_name = "sc-ops-models"
bucket_folder = "1.0"

#DB config
instance = "sc-ops-db"
database = "sc-services"
username = "drupal_user"
password = "Drupal@123"
# host = "192.168.77.3"
# port = "5432"
host ="127.0.0.1"
port = "3308"
path = "C:/Users/priyanshu/Downloads/1.0"

def copyy():

    file_list=os.listdir(f"{path}")
    print (file_list)
    conn = psycopg2.connect(database=database, user=username, password=password, host=host, port= port)
    #Creating a cursor object using the cursor() method
    cursor = conn.cursor()

    # sql = "DELETE FROM model_coefficients"
    # cursor.execute(sql)
    # print("data from model_coefficients deleted Successfully........")

    # sql1 = "DELETE FROM season_definition"
    # cursor.execute(sql1)
    # print("data from season_deff deleted Successfully........")

    file_inserted = 0
    if file_list:
        for filename in file_list:
                print ("1")
                if filename=="Model_coefficients_carrier.csv":
                    print ("inside model")
                    # f"{bucket_mount_dir}/{prev_date}/"+filename
                    file  = pd.read_csv("C:/Users/priyanshu/Downloads/1.0/Model_coefficients_carrier.csv", sep=',')
                    file["version"] = bucket_folder
                    file["is_one_way"] = 0
                    file["currency"] = "USD"
                    file.rename(columns=({"(Intercept)":"Intercept"}),inplace=True)
                    df = file.iloc[:,[0,1,2,3,75,76,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74]]
                    df.to_csv("model_coeff.csv", index=False)
                    with open("model_coeff.csv", 'r') as f:    
                        next(f)  # Skip the header row.
                        cursor.copy_from(f, 'model_coefficients', columns = ('carrier','origin','destination','search_class','is_one_way','currency','type','Intercept','coefDate','coefDOW','coefDTD','v_season_1','v_season_2','v_season_3','v_season_4','v_season_5','dep_sin_1','dep_sin_2', 'dep_sin_3', 'dep_sin_4', 'dep_sin_5', 'dep_sin_6', 'dep_sin_7', 'dep_sin_8', 'dep_sin_9', 'dep_sin_10', 'dep_sin_11', 'dep_sin_12','dep_sin_13','dep_sin_14','dep_sin_15','dep_cos_1','dep_cos_2','dep_cos_3','dep_cos_4','dep_cos_5','dep_cos_6','dep_cos_7','dep_cos_8','dep_cos_9','dep_cos_10','dep_cos_11','dep_cos_12','dep_cos_13','dep_cos_14','dep_cos_15','dtd_sin_1','dtd_sin_2','dtd_sin_3','dtd_sin_4','dtd_sin_5','dtd_sin_6','dtd_sin_7','dtd_sin_8','dtd_sin_9','dtd_sin_10','dtd_sin_11','dtd_sin_12','dtd_sin_13','dtd_sin_14','dtd_sin_15','dtd_cos_1','dtd_cos_2','dtd_cos_3','dtd_cos_4','dtd_cos_5','dtd_cos_6','dtd_cos_7','dtd_cos_8','dtd_cos_9','dtd_cos_10','dtd_cos_11','dtd_cos_12','dtd_cos_13','dtd_cos_14','dtd_cos_15','version'), sep=',')
                        file_inserted += 1
                        print ("data copied")
                    
                
                if filename=="Season_Definition.csv":
                    print ("inside season")
                    with open("C:/Users/priyanshu/Downloads/1.0/Season_Definition.csv", 'r') as f:    
                        next(f)  # Skip the header row.
                        cursor.copy_from(f, 'season_definition' , sep=',')
                        file_inserted += 1
                    

                else:
                    print ("no data")
        else:
                # if inserted file is more than 0 then commit and continue else exit
                if file_inserted > 0:
                    conn.commit()
                else:
                    
                    conn.close()
                    
    else:
        print("No data present for this version")
        

copyy()