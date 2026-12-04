# open issues of the sessions module

- OI-S1 (s3al, FOMC drift): SKIPPED. The Federal Reserve calendar could not be fetched: the web-fetch tool returned "getaddrinfo ENOTFOUND www.federalreserve.gov" for
  https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (the host is outside the allowed network domains of this environment). As the addendum says, the section is skipped and logged;
  no dates were typed from memory, no calendar file written, no run, no registry row, nothing counted. To run it: allow www.federalreserve.gov in the session network settings and re-issue the section.
- OI-S2 (s3ag): XAUUSD is a long-track instrument; the loader's discovery cut ends 2018-12-31, so part B (2020-01-01 to 2021-12-31) is empty and the survivor rule cannot be met. See SS-22.
- OI-S3 (s3ah): only 4 instruments qualify (US30, NAS100, US2000, FRA40); GER40 and US500 have no M15 history in discovery. M15 history of the index CFDs starts in 2017, so the part boundary
  (quantile rule) falls on 2018-05-01 and the sample is about two years. See SS-13.
- OI-S4 (s3af index cell): few Asian ranges qualify (>= 20 of 28 bars present): the index cell has about 200 signals per definition in part A; its means are noisy.
