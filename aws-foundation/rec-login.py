# One-time AWS console sign-in link for recording the AWS Foundation labs. Run in AWS CloudShell:
#   curl -s https://raw.githubusercontent.com/dab8106/reel-media/ccr-5c690a4f-pav8b8/aws-foundation/rec-login.py | python3
# Creates (once) an admin role "claude-lab-recorder" and a helper user with no permanent keys, then prints a link (valid
# 15 minutes; console session 12 hours). Delete both in IAM when the recordings are done.
import json, subprocess, time, os, urllib.parse, urllib.request
def aws(*a, env=None):
    r = subprocess.run(["aws", *a, "--output", "json"], capture_output=True, text=True, env=env)
    return json.loads(r.stdout) if r.stdout.strip() else {}
print("Setting up a recording login (about a minute)...")
acct = aws("sts", "get-caller-identity")["Account"]
aws("iam", "create-user", "--user-name", "claude-lab-recorder")
aws("iam", "put-user-policy", "--user-name", "claude-lab-recorder", "--policy-name", "assume-recorder-role", "--policy-document",
    json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole", "Resource": f"arn:aws:iam::{acct}:role/claude-lab-recorder"}]}))
trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"AWS": f"arn:aws:iam::{acct}:user/claude-lab-recorder"}, "Action": "sts:AssumeRole"}]}
aws("iam", "create-role", "--role-name", "claude-lab-recorder", "--max-session-duration", "43200", "--assume-role-policy-document", json.dumps(trust))
aws("iam", "attach-role-policy", "--role-name", "claude-lab-recorder", "--policy-arn", "arn:aws:iam::aws:policy/AdministratorAccess")
for old in aws("iam", "list-access-keys", "--user-name", "claude-lab-recorder").get("AccessKeyMetadata", []):
    aws("iam", "delete-access-key", "--user-name", "claude-lab-recorder", "--access-key-id", old["AccessKeyId"])
k = aws("iam", "create-access-key", "--user-name", "claude-lab-recorder")["AccessKey"]
env = {x: y for x, y in os.environ.items() if not x.startswith(("AWS_CONTAINER", "AWS_SESSION", "AWS_PROFILE"))}
env.update(AWS_ACCESS_KEY_ID=k["AccessKeyId"], AWS_SECRET_ACCESS_KEY=k["SecretAccessKey"], AWS_REGION="ap-south-1")
c = None
for i in range(15):
    time.sleep(8)
    c = aws("sts", "assume-role", "--role-arn", f"arn:aws:iam::{acct}:role/claude-lab-recorder", "--role-session-name", "lab-recording", "--duration-seconds", "43200", env=env).get("Credentials")
    if c: break
aws("iam", "delete-access-key", "--user-name", "claude-lab-recorder", "--access-key-id", k["AccessKeyId"])
if not c: raise SystemExit("Could not create the session. Send Claude a screenshot of this terminal.")
s = json.dumps({"sessionId": c["AccessKeyId"], "sessionKey": c["SecretAccessKey"], "sessionToken": c["SessionToken"]})
t = json.load(urllib.request.urlopen("https://signin.aws.amazon.com/federation?Action=getSigninToken&Session=" + urllib.parse.quote(s)))["SigninToken"]
dest = urllib.parse.quote("https://ap-south-1.console.aws.amazon.com/console/home?region=ap-south-1")
print("\nPASTE THIS LINK TO CLAUDE (open within 15 minutes; the session lasts 12 hours):\n")
print("https://signin.aws.amazon.com/federation?Action=login&Issuer=dabeer.ai&Destination=" + dest + "&SigninToken=" + t)
