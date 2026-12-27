# Usage

## Data export (any account)

1. In Instagram, open Accounts Centre and request a download of your information.
2. Choose **JSON** as the format.
3. When the ZIP arrives: `insta-archive export your.zip -o archive`.

## Official API (Business or Creator accounts)

1. Create an app at developers.facebook.com and add the Instagram product.
2. Generate an access token for your own account in the App Dashboard.
3. Set it in your shell as `INSTAGRAM_ACCESS_TOKEN`, then run `insta-archive api -o archive`.

Treat the token like a password. Do not commit it. Meta changes this API from time to time, so check their documentation if a call fails.
