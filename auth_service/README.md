To test the code first run 'my_auth.py' -> 'python my_auth.py'

and then do these steps, in a different terminal, to register a user , login and get user info:

#Register User: 
Invoke-RestMethod -Uri http://127.0.0.1:5000/register -Method Post -Headers @{ "Content-Type"="application/json" } -Body '{"username":"testuser","email":"test@example.com","password":"testpassword"}'

                                                                                                     
#Login User: 
$response = Invoke-RestMethod -Uri http://127.0.0.1:5000/login -Method Post -Headers @{ "Content-Type"="application/json" } -Body '{"username":"testuser","password":"testpassword"}'
$token = $response.token

                                                            
                                                                                                      
#Get User Info:
Invoke-RestMethod -Uri http://127.0.0.1:5000/user -Method Get -Headers @{ "Authorization" = "Bearer $token" }

#Login admin:
$adminResponse = Invoke-RestMethod -Uri http://127.0.0.1:5000/login -Method Post -Headers @{ "Content-Type"="application/json" } -Body '{"username":"Admin1","password":"admin123"}'
$adminToken = $adminResponse.token

#Edit User:
Invoke-RestMethod -Uri http://127.0.0.1:5000/edit_user -Method Post -Headers @{ "Authorization" = "Bearer $adminToken"; "Content-Type"="application/json" } -Body '{"username":"testuser"}'


