# Deploy an application

An application starts faster when the deployment prepares two caches before the
first start. The first cache holds the bytecode of each Python module. The
second cache holds what the kernel compiles when it builds the container.

Python compiles a module to bytecode when it imports the module. Python keeps
the bytecode in `.pyc` files beside the module. If an installation has no
`.pyc` files, and Python cannot write them, each process compiles every module
again. For an application with about 3,000 modules, this adds 2 to 3 seconds
to each start.

The kernel keeps the compiled code of the container in
`var/cache/<environment>/container/`. Each build outside the `test`
environment writes this file, and the next build reads it. The key of each entry
is the source that the kernel generates, so the file never contains old code.
You do not clear it by hand.

This guide prepares both caches in the image of the `shop` application.

## Before you start

- You have an application with the name `shop`. If not,
  [create an application](../setup/new-application.md).
- The image installs the application with `uv sync`.

## Procedure

1. In the build of the image, set `UV_COMPILE_BYTECODE` before `uv sync`:

   ```dockerfile
   ENV UV_COMPILE_BYTECODE=1
   RUN uv sync --locked --no-dev
   ```

   uv compiles the bytecode of each package that it installs.
2. If the image installs the application in editable mode, compile its sources
   too:

   ```dockerfile
   RUN uv run --no-sync python -m compileall -q src
   ```

   An editable install keeps the sources outside the packages that uv compiles.
3. If the build of the image has the environment variables that the application
   reads, write the cache of the kernel:

   ```dockerfile
   RUN APP_ENV=prod uv run --no-sync shop cache:warmup
   ```

   The command runs the cache warmers. The build of its kernel writes the
   compiled code of the container. If the build of the image does not have these
   variables, do not do this step. The first start writes the cache.
4. Make sure that the processes of the application can write in `var/`.

   If the processes cannot write there, the kernel starts without the cache of
   the container. The start does not fail.
5. If the image has no `.pyc` files and its file system is read-only, set
   `PYTHONPYCACHEPREFIX`:

   ```dockerfile
   ENV PYTHONPYCACHEPREFIX=/tmp/pycache
   ```

   Python must be able to write in this directory. Python then writes the
   bytecode there, and the next start reads it.

## Check the start

1. Start the console twice, in the environment of production:

   ```sh
   APP_ENV=prod uv run shop debug:boot
   ```

   The second output shows the time of each phase of the build.
2. Read the last line of the second output. It shows that the kernel compiled no
   code, for example `Factory code: 2261 loaded from the cache, 0 compiled`.

> [!NOTE]
> If you remove `var/cache/<environment>` with `cache:clear`, the next start
> writes the cache again.

## Next step

[Test an application](testing.md).
