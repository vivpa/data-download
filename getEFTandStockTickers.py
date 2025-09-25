import json

import boto3
import intrinio_sdk as intrinio
import pandas as pd
from botocore.exceptions import ClientError


def getSecretsIntrinioApiKey():
    secretName = "INTRINIO_API_KEY"
    regionName = "us-west-2"

    # Create a Secrets Manager client
    session = boto3.session.Session()
    client = session.client(service_name="secretsmanager", region_name=regionName)

    try:
        get_secret_value_response = client.get_secret_value(SecretId=secretName)

    except ClientError as e:
        # For a list of exceptions thrown, see
        # https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html
        raise e

    # Decrypts secret using the associated KMS key.
    strSecret = get_secret_value_response["SecretString"]
    dictSecret = json.loads(strSecret)

    return dictSecret["INTRINIO_API_KEY"]


# Function for getting the intrinio ETF and stock tickers
def getEtfAndStockTickers():
    intrinioApiKey = getSecretsIntrinioApiKey()

    intrinio.ApiClient().set_api_key(intrinioApiKey)
    intrinio.ApiClient().allow_retries(True)

    # Getting the ETF tickers in intrinio
    active = True
    delisted = False
    code = "ETF"
    currency = "USD"
    ticker = ""
    name = ""
    compositeMic = "USCOMP"
    exchangeMic = ""
    stockPricesAfter = ""
    stockPricesBefore = ""
    cik = ""
    figi = ""
    compositeFigi = ""
    shareClassFigi = ""
    figiUniqueId = ""
    includeNonFigi = False
    pageSize = 4000
    primaryListing = ""

    i = 0
    dfEtfTickers = pd.DataFrame()
    dictData = None  # Initialize dictData
    while 1:
        if i == 0:
            nextPage = ""
        else:
            nextPage = dictData["next_page"]

        response = intrinio.SecurityApi().get_all_securities(
            active=active,
            delisted=delisted,
            code=code,
            currency=currency,
            ticker=ticker,
            name=name,
            composite_mic=compositeMic,
            exchange_mic=exchangeMic,
            stock_prices_after=stockPricesAfter,
            stock_prices_before=stockPricesBefore,
            cik=cik,
            figi=figi,
            composite_figi=compositeFigi,
            share_class_figi=shareClassFigi,
            figi_unique_id=figiUniqueId,
            include_non_figi=includeNonFigi,
            page_size=pageSize,
            primary_listing=primaryListing,
            next_page=nextPage,
        )
        dictData = response.to_dict()

        dfTickerNames = pd.DataFrame(
            [
                (eachSecurity["ticker"], eachSecurity["name"])
                for eachSecurity in dictData["securities"]
            ],
            columns=["Ticker", "Name"],
        )

        # Set ticker as index
        dfTickerNames = dfTickerNames.copy()
        dfTickerNames = dfTickerNames.set_index("Ticker")

        # Sort by index
        dfTickerNames = dfTickerNames.sort_index()

        # Dropping duplicate tickers
        dfTickerNames.index.drop_duplicates()

        if dfEtfTickers.empty:
            dfEtfTickers = dfTickerNames.copy()
        else:
            dfEtfTickers = pd.concat([dfEtfTickers, dfTickerNames])

        if dictData["next_page"] == None:
            break

        i = i + 1

    # Sort by index
    dfEtfTickers = dfEtfTickers.sort_index()

    # Dropping duplicate tickers
    dfEtfTickers.index.drop_duplicates()

    # Getting the stock tickers in intrinio
    code = "EQS"

    i = 0
    dfStockTickers = pd.DataFrame()
    while 1:
        if i == 0:
            nextPage = ""
        else:
            nextPage = dictData["next_page"]

        response = intrinio.SecurityApi().get_all_securities(
            active=active,
            delisted=delisted,
            code=code,
            currency=currency,
            ticker=ticker,
            name=name,
            composite_mic=compositeMic,
            exchange_mic=exchangeMic,
            stock_prices_after=stockPricesAfter,
            stock_prices_before=stockPricesBefore,
            cik=cik,
            figi=figi,
            composite_figi=compositeFigi,
            share_class_figi=shareClassFigi,
            figi_unique_id=figiUniqueId,
            include_non_figi=includeNonFigi,
            page_size=pageSize,
            primary_listing=primaryListing,
            next_page=nextPage,
        )
        dictData = response.to_dict()

        dfTickerNames = pd.DataFrame(
            [
                (eachSecurity["ticker"], eachSecurity["name"])
                for eachSecurity in dictData["securities"]
            ],
            columns=["Ticker", "Name"],
        )

        # Set ticker as index
        dfTickerNames = dfTickerNames.copy()
        dfTickerNames = dfTickerNames.set_index("Ticker")

        # Sort by index
        dfTickerNames = dfTickerNames.sort_index()

        # Dropping duplicate tickers
        dfTickerNames.index.drop_duplicates()

        if dfStockTickers.empty:
            dfStockTickers = dfTickerNames.copy()
        else:
            dfStockTickers = pd.concat([dfStockTickers, dfTickerNames])

        if dictData["next_page"] == None:
            break

        i = i + 1

    # Sort by index
    dfStockTickers = dfStockTickers.sort_index()

    # Dropping duplicate tickers
    dfStockTickers.index.drop_duplicates()

    return dfEtfTickers, dfStockTickers


# --------------------------------------------------------------
# MAIN CODE
# --------------------------------------------------------------

dfEtfTickers, dfStockTickers = getEtfAndStockTickers()

dfEtfTickers.to_csv("dfEtfTickers.csv")
dfStockTickers.to_csv("dfStockTickers.csv")
