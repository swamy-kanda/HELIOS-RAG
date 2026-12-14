# Yocto Project Build and Custom Layers

## What Yocto provides
The Yocto Project is a collection of tools and metadata used to build customized Linux distributions. BitBake executes tasks described by recipes. OpenEmbedded metadata includes recipes, classes, configuration, append files, and machine definitions.

## Core concepts
- Layer: a collection of related metadata, usually named `meta-*`.
- Recipe (`.bb`): describes how to fetch, configure, compile, install, and package software.
- Append (`.bbappend`): extends or modifies a recipe from another layer.
- Configuration: controls machine, distro, image, features, and build behavior.
- Image recipe: defines the packages and image contents.
- Machine configuration: describes board-specific build settings.

## Typical workflow
```bash
source oe-init-build-env build
bitbake-layers show-layers
bitbake-layers show-recipes
bitbake <image-name>
```
The exact setup script, machine, distro, and image name depend on the vendor BSP.

## Add a custom layer
A common workflow is:
```bash
bitbake-layers create-layer ../meta-myproduct
bitbake-layers add-layer ../meta-myproduct
bitbake-layers show-layers
```
Review the generated `conf/layer.conf`, set compatible layer series appropriately, and add recipes under suitable directories.

## Recipe skeleton
```bitbake
SUMMARY = "Example application"
LICENSE = "CLOSED"

SRC_URI = "file://hello.sh"

S = "${WORKDIR}"

do_install() {
    install -d ${D}${bindir}
    install -m 0755 ${WORKDIR}/hello.sh ${D}${bindir}/hello
}
```

## Debugging build failures
- Read the first meaningful `ERROR:` line and inspect the task log named in the message.
- Use `bitbake -e recipe-name` to inspect expanded variables.
- Use `bitbake-layers show-appends` to see append relationships.
- Check `MACHINE`, `DISTRO`, layer compatibility, `SRC_URI`, checksums, licenses, and task dependencies.
- After modifying metadata, rerun the smallest affected target before rebuilding the whole image.

## Important
Yocto branches and vendor BSPs differ. Do not assume a command, variable, kernel version, or layer compatibility from one release applies to another. Use the documentation matching the checked-out release and vendor manifest.
