# NativeMetal Render-Fix Backport Patches

Ordered patches for [FoXLinne/NativeMetal](https://github.com/FoXLinne/NativeMetal) at base commit `384e1a176c6ee3054a12238ce8139279971e5894` (`port/marble-a725-ios18`), backporting upstream commits `3ecd503b`, `f3cfc3ec`, and `e907ca74` (IOSurface presentation/program identity, indirect texture heaps, scheme-less metallib paths, and A725 sync-path adaptations).

Apply in order on top of `384e1a176c6ee3054a12238ce8139279971e5894`:

```sh
git am patches/nativemetal/*.patch
```

1. `0001-backport-sync-IOSurface-presentation-program-identit.patch` (`6cebe23`)
2. `0002-adapt-backport-to-384e1a1-disable-texture-presence-f.patch` (`87bb0d6`)
3. `0003-adapt-drop-scheduled-present-helper-check-for-old-ba.patch` (`ec176fd`)
