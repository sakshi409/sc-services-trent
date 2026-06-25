## steps to set-up sc-services repo
1. Create a seatcash directory.
2. Clone these repos sc-services, sc-services-master.
3. Change directory to sc-services
4. Add sc_master as new remote using command:
git remote add sc_master https://source.developers.google.com/p/sc-primaryworkspace/r/sc-services-master
5. git fetch origin
6. git fetch sc_master


# code workflow.
1. update your local remote master branch.
git checkout sc_master/master
git pull sc_master master

2. checkout to develop branch.
git checkout develop

3. take latest from origin develop branch
git pull origin develop

4. merge master to develop
git merge sc_master/master

5. create a feature branch from develop
git checkout -b feature/abc

6. push changes to feature branch
git push origin feature/abc


# Running funcational tests 
1. Run a smoke tests
`postman collection run -e tests/v1/environments/develop.json tests/v1/smoke/*`

2.Run a Regression tests
`postman collection run -e tests/v1/environments/develop.json tests/v1/regression/*`
