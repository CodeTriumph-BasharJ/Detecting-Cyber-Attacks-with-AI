# GitLab Runner Setup

This project can use a local GitLab Runner to run CI jobs on your machine. The integration job uses Docker Compose and Docker-in-Docker, so the runner must use the Docker executor with privileged mode enabled.

## What This Is For

Use this guide when CI jobs should run on your own machine.

## Prerequisites

- Docker Desktop is installed and running.
- GitLab Runner is installed.
- You have a project runner authentication token from GitLab.

Do not commit runner tokens. Tokens belong in your local runner config only.

## Get A Runner Token

In GitLab:

1. Open the project.
2. Go to `Settings` -> `CI/CD`.
3. Expand `Runners`.
4. Create project runner
5. Tags: docker
6. Check "Run untagged jobs"
7. Add description
8. Lock to current project
9. Submit

The following screen shows the command to register runner on your own machine (which also shows url and token)

## Register The Runner

From your machine:

```bash
gitlab-runner register
```

Recommended answers:

```text
GitLab instance URL: https://gitlab.csc.uvic.ca
Runner authentication token: ...
Description: your-machine-name
Executor: docker
Default Docker image: python:3.12-slim
```

After registration, GitLab Runner writes its config to:

```text
~/.gitlab-runner/config.toml
```

## Enable Privileged Mode

Open `~/.gitlab-runner/config.toml` and find your runner:

```toml
[[runners]]
  executor = "docker"
```

Inside that runner's `[runners.docker]` section, set:

```toml
[runners.docker]
  privileged = true
```

This is required for Docker-in-Docker jobs.

## Recommended Networking Setting

If the integration job fails with an error like:

```text
dial tcp: lookup docker ... no such host
```

add this to the same `[[runners]]` block:

```toml
[[runners]]
  environment = ["FF_NETWORK_PER_BUILD=1"]
```

Do not set `network_mode` when using this setting.

## Restart The Runner

After editing `config.toml`, restart the runner so it loads the change.

If installed with Homebrew:

```bash
gitlab-runner restart
```

If running manually, stop the current runner process and start it again:

```bash
gitlab-runner run
```

## Verify The Runner

Check the runner is registered:

```bash
gitlab-runner list
```

## Example Config

This is a minimal example. Do not copy tokens between machines.

```toml
concurrent = 1
check_interval = 0
shutdown_timeout = 0

[[runners]]
  name = "local-docker-runner"
  url = "https://gitlab.csc.uvic.ca"
  token = "glrt-..."
  executor = "docker"
  environment = ["FF_NETWORK_PER_BUILD=1"]

  [runners.docker]
    tls_verify = false
    image = "python:3.12-slim"
    privileged = true
    disable_entrypoint_overwrite = false
    oom_kill_disable = false
    disable_cache = false
    volumes = ["/cache"]
    shm_size = 0
```

## Notes

- Docker-in-Docker requires privileged mode with the Docker executor.
- The hostname `docker` in CI comes from the service alias, not from Docker Desktop.
- The JMeter job only creates result artifacts after Docker Compose starts successfully.
- If CI reports `tests/results/: no matching files`, check earlier logs first. It often means the job failed before JMeter ran.

## References

- GitLab runner registration docs: https://docs.gitlab.com/runner/register/
- GitLab Docker executor docs: https://docs.gitlab.com/runner/executors/docker/
- GitLab Docker-in-Docker docs: https://docs.gitlab.com/ci/docker/using_docker_build/
