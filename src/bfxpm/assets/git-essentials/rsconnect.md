# Secrets

```{r echo=FALSE, eval=FALSE}
library(rsconnect)
rsconnect::setAccountInfo(
   name=Sys.getenv('RSCONNECT_NAME', 'your_account'),
   token=Sys.getenv('RSCONNECT_TOKEN', 'your_token'),
   secret=Sys.getenv('RSCONNECT_SECRET', 'your_secret')
)
deployApp(appDir="app/", appName="essentials")
```