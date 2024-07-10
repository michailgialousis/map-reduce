import requests

# url = "http://localhost:32139/users"
# kubectl port-forward pod/flask-auth-0 32139:19929

data = {"username": "Admin112341241243142342", "password": "admin123"}
url = "http://localhost:32139/login" # minikube

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTcyMDE5ODQ1NSwianRpIjoiZDYzNmNlMDYtOWM2NS00MjA3LWFlYTEtMWJjZjcxOTcxOTg5IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6eyJpZCI6MSwidXNlcm5hbWUiOiJBZG1pbjEiLCJlbWFpbCI6ImFkbWluQHR1Yy5nciIsInJvbGUiOiJhZG1pbiJ9LCJuYmYiOjE3MjAxOTg0NTUsImNzcmYiOiJiOTUzOGNiOS1kNzIwLTQ1ZmItOTMwMy1lMjI5NWUyNTQ1N2QiLCJleHAiOjE3MjAxOTkzNTV9.ZSt19PZg-0gO_4dbT7ZijEAtdwPmGw-jDlVKvXVqGuA"

try:
    # response = requests.get(url=url, headers={"Authorization": f"Bearer {token}"})
    response = requests.post(
            url=url,
            headers={"Content-Type": "application/json"},
            json=data,
        )
    print(response)
    print(response.content)
except requests.exceptions.RequestException as e:
    print(f"Error: {e}")
