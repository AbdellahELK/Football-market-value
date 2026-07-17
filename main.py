import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
import re
warnings.filterwarnings('ignore')

# Configuration des graphiques
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10


def show_df(df_obj, name="DataFrame", max_rows=15):
    print(f"\n--- {name} ---")
    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_colwidth', 30)
    pd.set_option('display.width', 200)
    print(df_obj.head(max_rows).to_string(index=True))
    print(f"... ({len(df_obj)} lignes au total)")
    print("-" * 50)


def clean_height(height_str):
    if pd.isna(height_str):
        return np.nan
    try:
        match = re.search(r'(\d+)[m,.](\d+)', str(height_str))
        if match:
            meters = int(match.group(1))
            cm = int(match.group(2))
            # Si le format est "1m87" → 187 cm
            # Si le format est "1.87m" → 187 cm
            if meters == 1 and cm >= 50:
                return meters * 100 + cm
            elif meters == 1 and cm < 50:
                return meters * 100 + cm * 10
            else:
                return meters * 100 + cm
        # Essayer un format simple comme "187"
        if str(height_str).replace('.', '').isdigit():
            val = float(height_str)
            if val < 3:  # Format en mètres
                return int(val * 100)
            return int(val)
    except:
        pass
    return np.nan


def clean_market_value(value):
    if pd.isna(value):
        return np.nan
    try:
        val = float(value)
        # Si c'est déjà en millions
        if val < 1000:
            return val
        # Sinon c'est en euros, convertir en millions
        return val / 1_000_000
    except:
        return np.nan


def clean_contract_until(contract):
    if pd.isna(contract):
        return np.nan
    try:
        match = re.search(r'(\d{4})', str(contract))
        if match:
            return int(match.group(1))
    except:
        pass
    return np.nan
if __name__ == "__main__":
    # A. COLLECTE DES DONNÉES
    csv_path = 'C:/Users/MSI DE MOHAMED/PycharmProjects/PythonProject14/Football-market-value/scraper/output/all_leagues_players.csv'
    try:
        df = pd.read_csv(csv_path, on_bad_lines='skip')
        print(f"\n Dataset chargé avec succès!")
        print(f"   Nombre d'observations: {len(df)}")
        print(f"   Nombre de variables: {len(df.columns)}")
    except FileNotFoundError:
        print(f"\n ERREUR: Le fichier '{csv_path}' n'a pas été trouvé!")
        print("   Veuillez modifier la variable 'csv_path' avec le bon chemin.")
        print("   Exemple: csv_path = 'C:/chemin/vers/players_data.csv'")
        exit()

    print(f"\n Colonnes disponibles:")
    for i, col in enumerate(df.columns, 1):
        print(f"   {i}. {col}")

    # Description des variables
    variables_desc = {
        'name': 'Nom du joueur',
        'club': 'Club actuel',
        'url': 'URL du profil Transfermarkt',
        'age': 'Âge du joueur',
        'nationality': 'Nationalité du joueur',
        'height': 'Taille (convertie en cm)',
        'position': 'Position sur le terrain',
        'preferred_foot': 'Pied fort (droit/gauche)',
        'contract_until': "Année d'expiration du contrat",
        'market_value': "Valeur de marché en millions d'euros",
        'league': 'Ligue (premier_league, la_liga, bundesliga)'
    }
    print("\n| Variable          | Description                                      |")
    print("|-------------------|--------------------------------------------------|")
    for var in df.columns:
        desc = variables_desc.get(var, 'Non documentée')
        print(f"| {var:<17} | {desc:<48} |")

    show_df(df, "APERÇU DES DONNÉES BRUTES", max_rows=10)
    # B. PRÉTRAITEMENT
    print("\n1. VALEURS MANQUANTES")
    missing = df.isnull().sum()
    missing_pct = (missing / len(df)) * 100
    missing_df = pd.DataFrame({
        'Variable': missing.index,
        'Valeurs manquantes': missing.values,
        'Pourcentage (%)': missing_pct.values.round(2)
    })
    missing_df = missing_df[missing_df['Valeurs manquantes'] > 0].sort_values(
        'Pourcentage (%)', ascending=False
    )
    if len(missing_df) > 0:
        print("\nVariables avec valeurs manquantes:")
        print(missing_df.to_string(index=False))
    else:
        print("\n Aucune valeur manquante détectée")
    df_original = df.copy()
    print("\n2. NETTOYAGE DES DONNÉES")
    # Convertir height 1m87 a 187 cm
    if 'height' in df.columns:
        df['height_cm'] = df['height'].apply(clean_height)
        print(f" height converti en cm (ex: '1m87' → 187)")
        print(f"  Exemples: {df['height'].head(3).tolist()} → {df['height_cm'].head(3).tolist()}")
    # Convertir market_value en millions
    if 'market_value' in df.columns:
        df['market_value_m'] = df['market_value'].apply(clean_market_value)
        print(f" market_value converti en millions d'euros")
        print(f"  Exemples: {df['market_value'].head(3).tolist()} → {df['market_value_m'].head(3).tolist()}")
    # Extraire l'année du contrat
    if 'contract_until' in df.columns:
        df['contract_year'] = df['contract_until'].apply(clean_contract_until)
        print(f" contract_until converti en année")
        print(f"  Exemples: {df['contract_until'].head(3).tolist()} → {df['contract_year'].head(3).tolist()}")
    print("\n3. TRAITEMENT DES VALEURS MANQUANTES")
    # Suppression des lignes avec market_value manquant
    before = len(df)
    df = df.dropna(subset=['market_value_m'])
    print(f" market_value: {before - len(df)} lignes supprimées")
    # Remplissage des autres valeurs manquantes
    if 'age' in df.columns:
        df['age'] = pd.to_numeric(df['age'], errors='coerce')
        df['age'] = df['age'].fillna(df['age'].median())
        print(" Âge: rempli avec la médiane")
    if 'height_cm' in df.columns:
        df['height_cm'] = df['height_cm'].fillna(df['height_cm'].median())
        print(" Taille: remplie avec la médiane")
    if 'position' in df.columns:
        df['position'] = df['position'].fillna('Unknown')
        print(" Position: remplie avec 'Unknown'")
    if 'preferred_foot' in df.columns:
        df['preferred_foot'] = df['preferred_foot'].fillna('Unknown')
        print(" Pied: rempli avec 'Unknown'")
    if 'contract_year' in df.columns:
        df['contract_year'] = df['contract_year'].fillna(df['contract_year'].median())
        print(" Année contrat: remplie avec la médiane")
    print(f"\n Dataset nettoyé: {len(df)} observations (original: {len(df_original)})")
    print("\n4. DOUBLONS")
    duplicates = df.duplicated().sum()
    print(f"Nombre de doublons détectés: {duplicates}")
    if duplicates > 0:
        df = df.drop_duplicates()
        print(f" Doublons supprimés")
        print(f"  Dataset après suppression: {len(df)} observations")
    else:
        print(" Aucun doublon détecté")
    print("\n5. VALEURS ABERRANTES")
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].boxplot(df['market_value_m'].dropna(), vert=True)
    axes[0].set_title('Distribution de market_value (M€)', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Market Value (M€)')
    Q1 = df['market_value_m'].quantile(0.25)
    Q3 = df['market_value_m'].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    outliers = df[(df['market_value_m'] < lower_bound) | (df['market_value_m'] > upper_bound)]
    print(f"\nMéthode IQR:")
    print(f"  - Q1: {Q1:.2f} M€")
    print(f"  - Q3: {Q3:.2f} M€")
    print(f"  - IQR: {IQR:.2f} M€")
    print(f"  - Bornes: [{lower_bound:.2f}, {upper_bound:.2f}] M€")
    print(f"  - Nombre d'outliers: {len(outliers)}")
    print(" Outliers conservés (valeurs élevées normales dans le football)")
    axes[1].hist(df['market_value_m'].dropna(), bins=50, color='skyblue',
                 edgecolor='black', alpha=0.7)
    axes[1].axvline(upper_bound, color='red', linestyle='--',
                    label=f'Limite supérieure: {upper_bound:.2f} M€')
    axes[1].set_title('Distribution avec limite des outliers', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Market Value (M€)')
    axes[1].set_ylabel('Fréquence')
    axes[1].legend()
    plt.tight_layout()
    plt.show()
    print("\n6. ENCODAGE DES VARIABLES CATÉGORIELLES")
    features_to_encode = ['league', 'position', 'preferred_foot']
    target = 'market_value_m'
    df_encoded = df.copy()
    label_encoders = {}
    for col in features_to_encode:
        if col in df_encoded.columns:
            le = LabelEncoder()
            df_encoded[col] = le.fit_transform(df_encoded[col].astype(str))
            label_encoders[col] = le
            print(f" {col} encodé ({len(le.classes_)} catégories: {list(le.classes_[:5])}...)")
    numeric_features = ['age', 'height_cm', 'contract_year']
    available_numeric = [f for f in numeric_features if f in df_encoded.columns]
    X_features = available_numeric + features_to_encode
    X_features = [f for f in X_features if f in df_encoded.columns]
    print(f"\nFeatures sélectionnées pour le modèle: {X_features}")

    print("\n7. NORMALISATION / STANDARDISATION")
    X = df_encoded[X_features].copy()
    y = df_encoded[target].copy()
    scaler = StandardScaler()
    if available_numeric:
        X[available_numeric] = scaler.fit_transform(X[available_numeric])
        print(f" Variables numériques standardisées: {available_numeric}")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"\n Données séparées:")
    print(f"  - Train: {len(X_train)} observations ({len(X_train)/len(X)*100:.1f}%)")
    print(f"  - Test:  {len(X_test)} observations ({len(X_test)/len(X)*100:.1f}%)")
    # C. ANALYSE EXPLORATOIRE (EDA)
    print("\n1. STATISTIQUES DESCRIPTIVES")
    numeric_cols_df = df[['age', 'height_cm', 'market_value_m', 'contract_year']].select_dtypes(include=[np.number])
    print(numeric_cols_df.describe().round(2).to_string())
    print("\n2. HISTOGRAMMES")
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes[0, 0].hist(df['market_value_m'], bins=50, color='skyblue', edgecolor='black', alpha=0.7)
    axes[0, 0].set_title('Distribution de la Valeur de Marché', fontsize=12, fontweight='bold')
    axes[0, 0].set_xlabel('Market Value (M€)')
    axes[0, 0].set_ylabel('Fréquence')
    axes[0, 0].axvline(df['market_value_m'].mean(), color='red', linestyle='--',
                       label=f'Moyenne: {df["market_value_m"].mean():.2f} M€')
    axes[0, 0].legend()
    axes[0, 1].hist(df['age'], bins=30, color='lightgreen', edgecolor='black', alpha=0.7)
    axes[0, 1].set_title("Distribution de l'Âge", fontsize=12, fontweight='bold')
    axes[0, 1].set_xlabel('Âge')
    axes[0, 1].set_ylabel('Fréquence')
    axes[0, 1].axvline(df['age'].mean(), color='red', linestyle='--',
                       label=f'Moyenne: {df["age"].mean():.1f} ans')
    axes[0, 1].legend()
    league_counts = df['league'].value_counts()
    axes[1, 0].barh(league_counts.index, league_counts.values, color='lightcoral', edgecolor='black')
    axes[1, 0].set_title('Nombre de Joueurs par Ligue', fontsize=12, fontweight='bold')
    axes[1, 0].set_xlabel('Nombre de Joueurs')
    for i, v in enumerate(league_counts.values):
        axes[1, 0].text(v + 5, i, str(v), va='center', fontweight='bold')
    position_counts = df['position'].value_counts().head(10)
    axes[1, 1].barh(position_counts.index, position_counts.values, color='lightyellow', edgecolor='black')
    axes[1, 1].set_title('Top 10 Positions', fontsize=12, fontweight='bold')
    axes[1, 1].set_xlabel('Nombre de Joueurs')
    plt.tight_layout()
    plt.show()
    print("\n3. BOXPLOTS")
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    sns.boxplot(data=df, x='league', y='market_value_m', ax=axes[0, 0], palette='Set2')
    axes[0, 0].set_title('Market Value par Ligue', fontsize=12, fontweight='bold')
    axes[0, 0].tick_params(axis='x', rotation=45)
    top_positions = df['position'].value_counts().head(8).index
    df_top_pos = df[df['position'].isin(top_positions)]
    sns.boxplot(data=df_top_pos, x='position', y='market_value_m', ax=axes[0, 1], palette='Set3')
    axes[0, 1].set_title('Market Value par Position (Top 8)', fontsize=12, fontweight='bold')
    axes[0, 1].tick_params(axis='x', rotation=45)
    sns.boxplot(data=df, x='league', y='age', ax=axes[1, 0], palette='Set1')
    axes[1, 0].set_title('Âge par Ligue', fontsize=12, fontweight='bold')
    axes[1, 0].tick_params(axis='x', rotation=45)
    sns.boxplot(data=df_top_pos, x='position', y='height_cm', ax=axes[1, 1], palette='Set2')
    axes[1, 1].set_title('Taille par Position (Top 8)', fontsize=12, fontweight='bold')
    axes[1, 1].tick_params(axis='x', rotation=45)
    plt.tight_layout()
    plt.show()
    print("\n4. MATRICE DE CORRÉLATION")
    numeric_cols = df[['age', 'height_cm', 'market_value_m', 'contract_year']].select_dtypes(include=[np.number]).columns
    correlation_matrix = df[numeric_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0,
                square=True, fmt='.2f', cbar_kws={"shrink": .8}, ax=ax)
    ax.set_title('Matrice de Corrélation', fontsize=14, fontweight='bold', pad=20)
    plt.tight_layout()
    plt.show()
    print("\nPrincipales corrélations avec market_value_m:")
    corr_with_target = correlation_matrix['market_value_m'].drop('market_value_m').abs().sort_values(ascending=False)
    for var, corr in corr_with_target.items():
        print(f"  - {var}: {corr:.3f}")
    print("\n5. ANALYSE DES VARIABLES IMPORTANTES")
    print("\n Market Value moyen par Ligue:")
    league_avg = df.groupby('league')['market_value_m'].agg(['mean', 'median', 'count']).round(2)
    league_avg = league_avg.sort_values('mean', ascending=False)
    print(league_avg.to_string())
    print("\n Market Value moyen par Position (Top 10):")
    position_avg = df.groupby('position')['market_value_m'].agg(['mean', 'median', 'count']).round(2)
    position_avg = position_avg.sort_values('mean', ascending=False).head(10)
    print(position_avg.to_string())
    print("\n Top 10 Joueurs les plus chers:")
    top_players = df.nlargest(10, 'market_value_m')[['name', 'club', 'league', 'position', 'age', 'market_value_m']]
    print(top_players.to_string(index=False))
    # D. MACHINE LEARNING
    print("\n1. CONSTRUCTION DES MODÈLES")
    models = {
        'Linear Regression': LinearRegression(),
        'Ridge Regression': Ridge(random_state=42),
        'Lasso Regression': Lasso(random_state=42, max_iter=10000),
        'Random Forest': RandomForestRegressor(random_state=42, n_jobs=-1),
        'Gradient Boosting': GradientBoostingRegressor(random_state=42)
    }
    results = {}
    print("\nEntraînement des modèles\n")
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)
        results[name] = {'MAE': mae, 'RMSE': rmse, 'R2': r2, 'Model': model}
        print(f" {name}")
        print(f"  MAE: {mae:.2f} M€ | RMSE: {rmse:.2f} M€ | R²: {r2:.3f}")
    print("\n2. COMPARAISON DES ALGORITHMES")
    comparison_df = pd.DataFrame({
        'Modèle': list(results.keys()),
        'MAE (M€)': [round(results[m]['MAE'], 4) for m in results],
        'RMSE (M€)': [round(results[m]['RMSE'], 4) for m in results],
        'R² Score': [round(results[m]['R2'], 4) for m in results]
    })
    comparison_df = comparison_df.sort_values('R² Score', ascending=False).reset_index(drop=True)
    print(comparison_df.to_string(index=False))
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    axes[0].barh(comparison_df['Modèle'], comparison_df['MAE (M€)'], color='lightblue', edgecolor='black')
    axes[0].set_title('MAE par Modèle', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('MAE (M€)')
    axes[0].invert_yaxis()
    axes[1].barh(comparison_df['Modèle'], comparison_df['RMSE (M€)'], color='lightgreen', edgecolor='black')
    axes[1].set_title('RMSE par Modèle', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('RMSE (M€)')
    axes[1].invert_yaxis()
    axes[2].barh(comparison_df['Modèle'], comparison_df['R² Score'], color='lightcoral', edgecolor='black')
    axes[2].set_title('R² Score par Modèle', fontsize=12, fontweight='bold')
    axes[2].set_xlabel('R² Score')
    axes[2].invert_yaxis()
    plt.tight_layout()
    plt.show()
    best_model_name = comparison_df.iloc[0]['Modèle']
    print(f"\nMeilleur modèle: {best_model_name}")
    print(f"   R² Score: {comparison_df.iloc[0]['R² Score']:.4f}")
    print("\n3. VALIDATION CROISÉE")
    top_models = comparison_df.head(3)['Modèle'].tolist()
    cv_results = {}
    print("\nValidation croisée (5-fold)\n")
    for model_name in top_models:
        model = results[model_name]['Model']
        cv_scores = cross_val_score(model, X, y, cv=5, scoring='r2')
        cv_results[model_name] = {
            'mean_r2': cv_scores.mean(),
            'std_r2': cv_scores.std(),
            'scores': cv_scores
        }
        print(f" {model_name}")
        print(f"  R² moyen: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")
        print(f"  Scores: {[f'{s:.3f}' for s in cv_scores]}\n")
    print("\n4. OPTIMISATION DES HYPERPARAMÈTRES (GridSearchCV)")
    optimized_model = None
    if 'Random Forest' in top_models or 'Gradient Boosting' in top_models:
        best_for_opt = 'Random Forest' if 'Random Forest' in top_models else 'Gradient Boosting'
        print(f"\nOptimisation de {best_for_opt}...\n")
        if best_for_opt == 'Random Forest':
            param_grid = {
                'n_estimators': [100, 200],
                'max_depth': [10, 20, None],
                'min_samples_split': [2, 5],
                'min_samples_leaf': [1, 2]
            }
            grid_search = GridSearchCV(
                RandomForestRegressor(random_state=42, n_jobs=-1),
                param_grid, cv=3, scoring='r2', n_jobs=-1, verbose=1
            )
        else:
            param_grid = {
                'n_estimators': [100, 200],
                'learning_rate': [0.05, 0.1],
                'max_depth': [3, 5],
                'subsample': [0.8, 1.0]
            }
            grid_search = GridSearchCV(
                GradientBoostingRegressor(random_state=42),
                param_grid, cv=3, scoring='r2', n_jobs=-1, verbose=1
            )
        grid_search.fit(X_train, y_train)
        print(f"\n Meilleurs paramètres trouvés:")
        for param, value in grid_search.best_params_.items():
            print(f"  - {param}: {value}")
        print(f"\n Meilleur R² Score (CV): {grid_search.best_score_:.3f}")
        optimized_model = grid_search.best_estimator_
        y_pred_optimized = optimized_model.predict(X_test)
        mae_opt = mean_absolute_error(y_test, y_pred_optimized)
        rmse_opt = np.sqrt(mean_squared_error(y_test, y_pred_optimized))
        r2_opt = r2_score(y_test, y_pred_optimized)
        print(f"\n Performance du modèle optimisé:")
        print(f"  MAE: {mae_opt:.2f} M€")
        print(f"  RMSE: {rmse_opt:.2f} M€")
        print(f"  R²: {r2_opt:.3f}")
    print("E. ÉVALUATION")
    if optimized_model is not None:
        final_model = optimized_model
        final_model_label = f"{best_model_name} (Optimisé)"
    else:
        final_model = results[best_model_name]['Model']
        final_model_label = best_model_name
    y_pred_best = final_model.predict(X_test)
    final_mae = mean_absolute_error(y_test, y_pred_best)
    final_rmse = np.sqrt(mean_squared_error(y_test, y_pred_best))
    final_r2 = r2_score(y_test, y_pred_best)
    print(f"\nModèle final sélectionné: {final_model_label}")
    print(f"\nMétriques d'évaluation:")
    print(f"  MAE:  {final_mae:.2f} M€")
    print(f"  RMSE: {final_rmse:.2f} M€")
    print(f"  R²:   {final_r2:.3f}")
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].scatter(y_test, y_pred_best, alpha=0.6, color='steelblue', edgecolors='black')
    min_val = min(y_test.min(), y_pred_best.min())
    max_val = max(y_test.max(), y_pred_best.max())
    axes[0].plot([min_val, max_val], [min_val, max_val], 'r--', lw=2, label='Parfaite prédiction')
    axes[0].set_xlabel('Valeurs Réelles (M€)', fontsize=11)
    axes[0].set_ylabel('Prédictions (M€)', fontsize=11)
    axes[0].set_title('Prédictions vs Réelles', fontsize=12, fontweight='bold')
    axes[0].legend()
    axes[0].grid(alpha=0.3)
    residuals = y_test - y_pred_best
    axes[1].hist(residuals, bins=30, color='lightcoral', edgecolor='black', alpha=0.7)
    axes[1].axvline(0, color='red', linestyle='--', lw=2)
    axes[1].set_xlabel('Résidus (M€)', fontsize=11)
    axes[1].set_ylabel('Fréquence', fontsize=11)
    axes[1].set_title('Distribution des Résidus', fontsize=12, fontweight='bold')
    axes[1].grid(alpha=0.3, axis='y')
    plt.tight_layout()
    plt.show()
    # Importance des features
    feature_importance = None
    if hasattr(final_model, 'feature_importances_'):
        print("\n📊 Importance des Features:")
        feature_importance = pd.DataFrame({
            'Feature': X_features,
            'Importance': final_model.feature_importances_
        }).sort_values('Importance', ascending=False)
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.barh(feature_importance['Feature'], feature_importance['Importance'],
                color='lightgreen', edgecolor='black')
        ax.set_xlabel('Importance', fontsize=11)
        ax.set_title('Importance des Features', fontsize=12, fontweight='bold')
        ax.invert_yaxis()
        plt.tight_layout()
        plt.show()
        print(feature_importance.to_string(index=False))
    # F. INFÉRENCE
    print("\n1. TESTS SUR DE NOUVELLES DONNÉES")
    # Données fictives pour test
    new_players = pd.DataFrame({
        'age': [22, 28, 19, 25, 30],
        'height_cm': [180, 175, 185, 182, 178],
        'contract_year': [2028, 2027, 2029, 2028, 2026]
    })
    # Encodage
    test_leagues = ['premier_league', 'la_liga', 'bundesliga', 'la_liga', 'premier_league']
    test_positions = ['Attacker', 'Midfield', 'Defender', 'Midfield', 'Attacker']
    test_foots = ['Right', 'Left', 'Right', 'Right', 'Left']
    for col, test_values in [('league', test_leagues), ('position', test_positions),
                              ('preferred_foot', test_foots)]:
        if col in label_encoders:
            le = label_encoders[col]
            safe_values = [v if v in le.classes_ else le.classes_[0] for v in test_values]
            new_players[col] = le.transform(safe_values)
    new_players = new_players[X_features]
    if available_numeric:
        new_players[available_numeric] = scaler.transform(new_players[available_numeric])
    predictions = final_model.predict(new_players)
    test_players_info = pd.DataFrame({
        'Âge': [22, 28, 19, 25, 30],
        'Taille (cm)': [180, 175, 185, 182, 178],
        'Ligue': test_leagues,
        'Position': test_positions,
        'Pied': test_foots,
        'Valeur Prédite (M€)': predictions.round(2)
    })
    print("\n Prédictions pour de nouveaux joueurs:")
    print(test_players_info.to_string(index=False))
    print("\n2. INTERPRÉTATION DES PRÉDICTIONS")
    median_value = df['market_value_m'].median()
    q75_value = df['market_value_m'].quantile(0.75)
    for idx, row in test_players_info.iterrows():
        print(f"\nJoueur {idx+1}:")
        print(f"  - Âge: {row['Âge']} ans, Taille: {row['Taille (cm)']} cm")
        print(f"  - Ligue: {row['Ligue']}, Position: {row['Position']}")
        print(f"  - Valeur prédite: {row['Valeur Prédite (M€)']} M€")
        if row['Valeur Prédite (M€)'] > q75_value:
            print("   Joueur à haute valeur (top 25%)")
        elif row['Valeur Prédite (M€)'] > median_value:
            print("   Joueur à valeur moyenne-supérieure")
        else:
            print("   Joueur à valeur moyenne ou inférieure")
    # CONCLUSION
    top_feature = "N/A"
    if feature_importance is not None and len(feature_importance) > 0:
        top_feature = feature_importance.iloc[0]['Feature']
    print(f"""
 Modèles de Machine Learning entraînés et comparés
 Meilleur modèle: {final_model_label} (R² = {final_r2:.3f})
 Inférence testée sur de nouvelles données
 RÉSULTATS PRINCIPAUX:
- Le modèle peut prédire la valeur de marché avec une erreur moyenne de {final_mae:.2f} M€
- La feature la plus importante est: {top_feature}
- Le modèle est capable de généraliser sur de nouveaux joueurs
""")
    print("ANALYSE TERMINÉE")
    # Sauvegarder les modèles
    try:
        import joblib
        joblib.dump(final_model, 'best_model.pkl')
        joblib.dump(scaler, 'scaler.pkl')
        joblib.dump(label_encoders, 'label_encoders.pkl')
        print("\n Modèles sauvegardés: best_model.pkl, scaler.pkl, label_encoders.pkl")
    except Exception as e:
        print(f"\n⚠ Impossible de sauvegarder les modèles: {e}")