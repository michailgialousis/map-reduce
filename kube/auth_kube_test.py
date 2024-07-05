import requests

url = "http://localhost:32139/users"

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTcyMDE5ODQ1NSwianRpIjoiZDYzNmNlMDYtOWM2NS00MjA3LWFlYTEtMWJjZjcxOTcxOTg5IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6eyJpZCI6MSwidXNlcm5hbWUiOiJBZG1pbjEiLCJlbWFpbCI6ImFkbWluQHR1Yy5nciIsInJvbGUiOiJhZG1pbiJ9LCJuYmYiOjE3MjAxOTg0NTUsImNzcmYiOiJiOTUzOGNiOS1kNzIwLTQ1ZmItOTMwMy1lMjI5NWUyNTQ1N2QiLCJleHAiOjE3MjAxOTkzNTV9.ZSt19PZg-0gO_4dbT7ZijEAtdwPmGw-jDlVKvXVqGuA"
# kubectl port-forward pod/etcd-0 2379:2379
response = requests.get(url=url, headers={"Authorization": f"Bearer {token}"})

try:
    response = requests.post(url=url)
    print(response)
except requests.exceptions.RequestException as e:
    print(f"Error: {e}")
