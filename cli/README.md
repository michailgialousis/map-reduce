### To install needed dependencies:
    pip install -r requirements.txt

### To run setup file, go to cli directory:
    pip install --editable .

### How to log in:
    hello login
Input username and password, so you can get authenticated and generated a token for the session.

### How to run a job (when logged in):
    hello run -i <input_file> -o <output_file>

### How to display one running job:
    hello run show --jid <job_id>

### How to display all running jobs:
    hello run show-all

### How to administer (not implemented yet): 
    hello admin
