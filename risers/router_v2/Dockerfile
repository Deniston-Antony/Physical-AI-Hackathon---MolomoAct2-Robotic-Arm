# Router v2: the submitted router image + close push for v3 and FLUX without the 1.25x approach speed-up.
# One small layer of three files over the router image of 19 November.
FROM docker.io/denistonantony/policy-router@sha256:e41b06dd8e2c8cc86a3ea2bf69451415a8a9f42f28b0571d16c30ee973b9386f
COPY front.py /router/front.py
COPY policy.py server.py /v3/positronic/positronic/vendors/molmobot/
