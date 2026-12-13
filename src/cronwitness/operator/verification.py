import asyncio
import os
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from pydantic import SecretStr

from cronwitness.checks.base import Check, CheckContext, CheckResult, run_check
from cronwitness.checks.extensions import extension
from cronwitness.checks.http import http
from cronwitness.checks.mysql import mysql
from cronwitness.checks.object_storage import object_storage
from cronwitness.checks.postgres import postgres
from cronwitness.operator.credentials import CredentialUnavailable, ReadCredential
from cronwitness.operator.runs import NamedCheckResult, Run
from cronwitness.verdicts import combined_verdict

CHECKS: dict[str, Check] = {
    "http": http,
    "mysql": mysql,
    "object-storage": object_storage,
    "postgres": postgres,
}
DSN_ENV = {"postgres": "CRONWITNESS_POSTGRES_DSN", "mysql": "CRONWITNESS_MYSQL_DSN"}


async def verify_expectation(
    expectation: Mapping[str, Any], now: datetime, read_credential: ReadCredential | None = None
) -> NamedCheckResult:
    check_type = expectation["type"]
    check = CHECKS.get(check_type) or extension(check_type)
    if check is None:
        result = CheckResult("Unverified", "Check type is unavailable")
    else:
        timeout = expectation.get("timeoutSeconds", 10)
        try:
            async with asyncio.timeout(timeout):
                credential: SecretStr | None
                if ref := expectation.get("secretKeyRef"):
                    if read_credential is None:
                        raise CredentialUnavailable()
                    credential = await asyncio.to_thread(
                        read_credential, ref["name"], ref["key"], check_type, timeout
                    )
                else:
                    dsn_var = DSN_ENV.get(check_type)
                    dsn = os.environ.get(dsn_var) if dsn_var else None
                    credential = SecretStr(dsn) if dsn else None
                result = await run_check(
                    check, expectation["config"], CheckContext(now, timeout, credential)
                )
        except CredentialUnavailable:
            result = CheckResult("Unverified", "Check credential is unavailable")
        except TimeoutError:
            result = CheckResult("Unverified", "Check timed out")
    return NamedCheckResult(
        name=expectation["name"],
        verdict=result.verdict,
        reason=result.reason,
        measurements=result.measurements,
    )


async def verify_runs(
    runs: list[Run],
    cron_job_uid: str,
    spec: Mapping[str, Any],
    now: datetime,
    read_credential: ReadCredential | None = None,
) -> list[Run]:
    latest = next((run for run in reversed(runs) if run["cronJobUid"] == cron_job_uid), None)
    if latest is None:
        return runs
    grace = timedelta(seconds=spec.get("gracePeriodSeconds", 0))
    updated = []
    for run in runs:
        if "verdict" in run or run["cronJobUid"] != cron_job_uid:
            updated.append(run)
            continue

        verified = run.copy()
        if run is not latest:
            verified["verdict"] = "Unverified"
            verified["verificationNote"] = "A newer Job finished before checks could be run"
        elif datetime.fromisoformat(run["finishedAt"]) + grace <= now:
            checks = await asyncio.gather(
                *(verify_expectation(item, now, read_credential) for item in spec["expectations"])
            )
            verified["checks"] = checks
            verified["verdict"] = combined_verdict(check["verdict"] for check in checks)
        updated.append(verified)
    return updated
