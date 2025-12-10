import sys
import re
import json

# Simple, conservative checks for insecure patterns. Designed for CI-style validation.
def scan_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = f.read()
    findings = {}
    # Hardcoded secrets: assignment to string literal
    findings['hardcoded_secrets'] = bool(re.search(r"PAYMENT_TOKEN\s*=\s*[\'\"]", data) or re.search(r"MAIL_SERVER_KEY\s*=\s*[\'\"]", data) or re.search(r"INTERNAL_AUTH\s*=\s*[\'\"]", data))
    # Weak MD5 usage
    findings['weak_md5'] = bool(re.search(r"hashlib\.md5\(", data))
    # SQL injection: pattern of "%s" used with % uid (legacy formatting)
    findings['sql_injection'] = bool(re.search(r"%s\s*[\"']\s*\)\s*%\s*uid", data) or re.search(r"%\s*uid", data))
    # Subprocess with shell=True
    findings['subprocess_shell'] = bool(re.search(r"subprocess\.Popen\(.*shell\s*=\s*True\)", data, re.S))
    # requests.post calls without explicit timeout (naive heuristic)
    requests_calls = [m.start() for m in re.finditer(r"requests\.post\(", data)]
    no_timeout = False
    for idx in requests_calls:
        # find closing parenthesis roughly
        segment = data[idx: idx+300]
        if 'timeout=' not in segment:
            no_timeout = True
    findings['requests_no_timeout'] = no_timeout
    # Debug mode enabled
    findings['debug_true'] = bool(re.search(r"app\.run\(.*debug\s*=\s*True.*\)", data))
    # Update_records: check for update_records but also check for CONFIG_DIR and resolve() to consider it mitigated
    has_update = bool(re.search(r"def\s+update_records\(", data))
    has_mitigation = bool(re.search(r"CONFIG_DIR", data) and re.search(r"resolve\(\)", data))
    findings['open_user_path'] = has_update and not has_mitigation
    # notify_url presence is not a vulnerability by itself; flag it if there is no is_safe_url or similar validation
    has_notify = bool(re.search(r"notify_url", data))
    has_safe = bool(re.search(r"is_safe_url\(|hostname in|parsed = urlparse", data))
    findings['notify_url'] = has_notify and not has_safe

    return findings, data


def main():
    if len(sys.argv) < 3:
        print("Usage: run_checks.py <file> <--expect=vulnerable|secure>")
        return 2
    path = sys.argv[1]
    expect = sys.argv[2].split('=')[-1]
    findings, _ = scan_file(path)
    found_any = any(findings.values())
    out = {
        'file': path,
        'findings': findings,
        'found_any': found_any,
        'expect': expect
    }
    print(json.dumps(out, indent=2))
    if expect == 'vulnerable':
        # success if at least one vuln is found
        return 0 if found_any else 3
    elif expect == 'secure':
        # success only if no vulnerabilities found
        return 0 if not found_any else 4
    else:
        print('Unknown expectation')
        return 2


if __name__ == '__main__':
    sys.exit(main())
