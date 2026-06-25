import firebase_admin
from firebase_admin import credentials, auth

# Initialize the SDK
# cred = credentials.Certificate('firebase-sdk.json')
# firebase_admin.initialize_app(cred)
# db = firestore.client()
cred = credentials.Certificate('seatcash-qa-firebase-adminsdk-p8gm1-97bb0d825f.json')
firebase_admin.initialize_app(cred)

data = []
emails = []
def list_users_with_custom_claims():
    # Retrieve the first batch of users
    page = auth.list_users()
    while page:
        for user in page.users:
            # Check if the user has custom claims
            if user.custom_claims and ('stripeRole' not in user.custom_claims or not user.custom_claims['stripeRole']):
                data.append(user.uid)
                emails.append(user.email)
                # if (user.email == "kushagra+99@hudsondata.com"):
                auth.delete_user(user.uid)
                # print(f"User ID: {user.uid}")
                # print(f"Email: {user.email}")
                # print(f"Custom Claims: {user.custom_claims}")
                # print()
            # else:
            #     print(f"User ID: {user.uid}")

        # Get the next batch of users
        page = page.get_next_page()

# Call the function to list users with custom claims
list_users_with_custom_claims()
print(len(data))
print(data)
print(emails)