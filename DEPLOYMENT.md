# Prompt for your other Antigravity Agent

*Copy and paste the exact text below into your other laptop's Antigravity chat window:*

***

**User Request:**
I need you to deploy my `Research_Bot` project to my Oracle Cloud instance using SSH. The code is already prepared with a `Dockerfile`, `.dockerignore`, and `docker-compose.yml`.

Here is the exact step-by-step deployment plan I need you to execute:

1. **Transfer the Code:** 
   Connect to my Oracle instance via SCP/SFTP and copy the entire `Research_Bot` directory to the server (e.g., to `/home/ubuntu/Research_Bot` or `/home/opc/Research_Bot`). Make sure to include the `.env` file!

2. **Install Docker (if not already installed):**
   SSH into the Oracle instance and check if Docker is installed. If it isn't, run:
   ```bash
   sudo apt-get update
   sudo apt-get install -y docker.io docker-compose-v2
   sudo usermod -aG docker $USER
   ```
   *(If it's Oracle Linux instead of Ubuntu, use `yum` or `dnf` equivalents).*

3. **Deploy the Container:**
   Navigate into the `Research_Bot` directory on the server and run:
   ```bash
   docker compose up -d --build
   ```
   
4. **Verify:**
   Run `docker compose logs` to ensure the FastAPI server and APScheduler started successfully without crashing.

Please go ahead and execute this deployment now! Let me know if you need the SSH IP address or Private Key path to connect.
