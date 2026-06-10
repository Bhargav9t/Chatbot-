import os, dotenv, traceback
from supabase import create_client
dotenv.load_dotenv('.env')
url = os.getenv('SUPABASE_URL')
key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
c = create_client(url, key)
try:
    print(c.table('faq_rules').select('*').limit(1).execute())
except Exception as e:
    print('ERROR:', type(e), e)
