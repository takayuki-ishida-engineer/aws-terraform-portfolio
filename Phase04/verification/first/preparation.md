# 準備工程の記録

初回実行時のコンソール出力から転記した抜粋。独立した setup の生ログは保存されていない。資材取得の最終状態は [receipt.json](supply/receipt.json) と [preflight.json](preflight.json) を参照。

## setup.sh

```text
installing: gnupg gpgv openjdk-21-jdk-headless
W: Unable to read /etc/apt/apt.conf.d/80-applied-apt-retries - open (13: Permission denied)
E: List directory /var/lib/apt/lists/partial is missing. - Acquire (30: Read-only file system)
```

通常実行ではOS領域への書き込みが拒否された。権限拡張を要求した実行は完了結果を取得できず、導入成功は未確認。preflight 時点で root は false、gpgv と固定検索パスの Node は未検出。

## supply

初回の該当行

```text
OK   terraform gpgv not available: SHA-256 pins only
NG   maven RuntimeError: JDK 21 or later is missing (setup.sh installs it)
```

Maven のみの再試行（1回）

```text
NG   maven RuntimeError: JDK 21 or later is missing (setup.sh installs it)
```

preflight の fatal は空。ADD-JAVA-1 と ADD-JAVA-2 は開始前に実行不能となった。
