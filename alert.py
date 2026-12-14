import json
import os
import re
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

STATE = Path(__file__).with_name('seen.json')


def matches(title):
    def has(pattern):
        return re.search(pattern, title, re.I)

    data = has(r'\bdata\b|дата|өгөгд')
    analyst = has(r'\banalyst\b|аналист|аналитик|шинжээч')
    if data and (analyst or has(r'\bscientist\b|\bengineer(?:ing)?\b|сайнтист|инженер')):
        return True
    if analyst and has(r'\bfinanc|\brisk\b|\binvest|\bportfolio|\bsecurities\b'
                       r'|санхүү|эрсдэл|эрсдл|хөрөнгө оруулалт|портфолио|үнэт цаас'):
        return True
    # Finance-planning, BI and inventory analyst roles (non-technical analysts in finance, retail, mining and fintech).
    if analyst and has(r'\bfp\s*&\s*a\b|financial planning|санхүүгийн төлөвлөлт|\bbusiness performance\b'
                       r'|\bbi\b|business intelligence|\btreasury\b|\bcash management\b|\binventory\b'
                       r'|\bsupply chain\b|\bdemand planning\b|\bprocurement\b'):
        return True
    if has(r'\banalytics engineer'):
        return True
    # "AI" and any analyst title alert on their own, so "AI analyst" is covered too.
    if has(r'\bai\b') or analyst:
        return True
    # Tech architects only: bare "Архитектор" listings on Zangia are building design jobs.
    return bool(has(r'\barchitect\b|архитект(?:ор)?\b') and
                (data or has(r'\b(?:cloud|enterprise|solutions?|software|application|system|security|it)\b'
                             r'|клауд|аппликэйшн|шийдл|систем|програм|мэдээллийн технологи')))


def fetch_jobs(open_url=urlopen):
    jobs = {}
    # Zangia searches full listing text by whole word, so search every role word matches() needs in a title.
    for term in ('ai', 'data', 'дата', 'өгөгд', 'analyst', 'аналист', 'шинжээч', 'architect', 'архитект', 'архитектор',
                 'analytics', 'planning', 'inventory', 'treasury'):
        page, pages = 1, 1
        while page <= pages:
            url = 'https://hr-api.zangia.mn/api/job/public/list/search?' + urlencode({'search': term, 'page': page})
            with open_url(url, timeout=15) as response:
                result = json.load(response)
            if not isinstance(result.get('data'), list) or not isinstance(result.get('totalPages'), int):
                raise ValueError('Zangia search response changed')
            pages = result['totalPages']
            for job in result['data']:
                if not job.get('code') or not job.get('title'):
                    raise ValueError('Zangia search listing changed')
                jobs[job['code']] = job
            page += 1
    if not jobs:
        raise ValueError('Zangia search returned no data listings')
    return jobs


def send_email(jobs, test=False):
    recipient = os.environ['ALERT_EMAIL']
    message = EmailMessage()
    message['From'] = recipient
    message['To'] = recipient
    message['Subject'] = 'Zangia cloud alert test' if test else f'New data jobs: {len(jobs)}'
    message.set_content('Cloud email delivery is ready.' if test else '\n\n'.join(f"{job['title']}\nhttps://www.zangia.mn/job/{job['code']}" for job in jobs))
    with smtplib.SMTP('smtp.gmail.com', 587, timeout=30) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(recipient, os.environ['GMAIL_APP_PASSWORD'])
        smtp.send_message(message)


def main(fetch=fetch_jobs, send=send_email, state=STATE):
    jobs = fetch()
    previous = set(json.loads(state.read_text(encoding='utf-8'))) if state.exists() else None
    fresh = [] if previous is None else [job for code, job in jobs.items() if code not in previous and matches(job['title'])]
    if fresh:
        send(fresh)
    state.write_text(json.dumps(sorted((previous or set()) | jobs.keys())), encoding='utf-8')
    print(f'{len(fresh)} new matching jobs; {len(jobs)} listings checked')


if __name__ == '__main__':
    if '--test-email' in sys.argv:
        send_email([], test=True)
    else:
        main()
