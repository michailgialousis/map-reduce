import requests

# url = "http://localhost:19929/users"
# kubectl port-forward pod/flask-auth-0 19929:19929
# 59702
data = {"username": "Admin1", "password": "admin123"}
# url = "http://localhost:19929/login" # minikube
url = "http://127.0.0.1:19929/login"

# token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTcyMDE5ODQ1NSwianRpIjoiZDYzNmNlMDYtOWM2NS00MjA3LWFlYTEtMWJjZjcxOTcxOTg5IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6eyJpZCI6MSwidXNlcm5hbWUiOiJBZG1pbjEiLCJlbWFpbCI6ImFkbWluQHR1Yy5nciIsInJvbGUiOiJhZG1pbiJ9LCJuYmYiOjE3MjAxOTg0NTUsImNzcmYiOiJiOTUzOGNiOS1kNzIwLTQ1ZmItOTMwMy1lMjI5NWUyNTQ1N2QiLCJleHAiOjE3MjAxOTkzNTV9.ZSt19PZg-0gO_4dbT7ZijEAtdwPmGw-jDlVKvXVqGuA"

try:
    # response = requests.get(url=url, headers={"Authorization": f"Bearer {token}"})
    response = requests.post(
            url=url,
            headers={"Content-Type": "application/json"},
            json=data,
        )
    print(response)
    # print(response.content)
except requests.exceptions.RequestException as e:
    print(f"Error: {e}")
