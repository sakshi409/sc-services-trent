# GIT instructions

## 1. setup web-app repository in local

### create a new workspace 'seatcash'
```mkdir seatcash```

### switch to 'seatcash' workspace
```cd seatcash```

### clone 'sc-app' repository
```git clone ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app```

### switch to 'sc-app' directory
```cd sc-app```

### check your current/default remotes
```git remote -v```
```
origin	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app (fetch)
origin	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app (push)
```

### create a new remote 'sc-app-master'
```git remote add sc-app-master ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app-master```

### verify the new remote
```git remote -v```
```
origin	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app (fetch)
origin	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app (push)
sc-app-master	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app-master (fetch)
sc-app-master	ssh://<USER_ACCOUNT_NAME>@hudsondata.com@source.developers.google.com:2022/p/sc-primaryworkspace/r/sc-app-master (push)
```

### fetch contents
```git fetch sc-app-master```

```git fetch origin```

---
## 2. code workflow

###  switch to 'sc-app-master master' branch.
```git checkout sc-app-master/master```

###  take latest from 'sc-app-master master' branch.
```git pull sc-app-master master```

### switch to 'develop' branch.
```git checkout develop```

### take latest from 'origin develop' branch
```git pull origin develop```

### merge branch 'sc-app-master master' to branch 'origin develop'
```git merge sc-app-master/master```

### create a new branch 'feature/<FEATURE_NAME>' from branch 'origin develop'
```git checkout -b feature/<FEATURE_NAME>```

### push changes to feature branch
```git push origin feature/<FEATURE_NAME>```


# Dev instructions

## setup NVM and node v18

Follow [NVM Installation instructions](https://github.com/nvm-sh/nvm#installing-and-updating), as per your machine.

### get node v18
```nvm install 18```

### verify available node
```nvm ls```
```
       v14.20.1
       v16.17.1
->      v18.9.1
```

### use node v18
```nvm use 18```

### switch to 'sc-app' directory
```cd sc-app```
### install/update packages
use [clean-install](https://docs.npmjs.com/cli/v8/commands/npm-ci) from existing dependency tree package-lock.json
```npm ci```

###  start dev server
```ng serve```

### build for development env
```ng build --c development```

By default ng build uses -c production

# Test instructions

### framework in use
we are using [Jasmine test framework](https://jasmine.github.io/) with [Karma test runner](https://karma-runner.github.io/).

### run all unit tests
```ng test```

# Angular instructions


This project was generated with [Angular CLI](https://github.com/angular/angular-cli) version 14.2.3.

## Development server

Run `ng serve` for a dev server. Navigate to `http://localhost:4200/`. The application will automatically reload if you change any of the source files.

## Code scaffolding

Run `ng generate component component-name` to generate a new component. You can also use `ng generate directive|pipe|service|class|guard|interface|enum|module`.

## Build

Run `ng build` to build the project. The build artifacts will be stored in the `dist/` directory.

## Running unit tests

Run `ng test` to execute the unit tests via [Karma](https://karma-runner.github.io).

## Running end-to-end tests

Run `ng e2e` to execute the end-to-end tests via a platform of your choice. To use this command, you need to first add a package that implements end-to-end testing capabilities.

## Further help

To get more help on the Angular CLI use `ng help` or go check out the [Angular CLI Overview and Command Reference](https://angular.io/cli) page.
