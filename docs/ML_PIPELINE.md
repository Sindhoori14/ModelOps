# ML Pipeline & Preprocessing

All preprocessing steps (`SimpleImputer`, `OneHotEncoder`, `StandardScaler`, `MinMaxScaler`) are assembled inside a Scikit-learn `ColumnTransformer` + `Pipeline` fit **only** on the training split to prevent data leakage.
