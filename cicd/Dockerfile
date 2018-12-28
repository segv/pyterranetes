FROM debian:9

ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8

RUN DEBIAN_FRONTEND=noninteractive apt-get update
RUN DEBIAN_FRONTEND=noninteractive apt-get install -y apt-utils
RUN DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

RUN DEBIAN_FRONTEND=noninteractive apt-get install -y git curl build-essential libbz2-dev libsqlite3-dev libreadline-dev zlib1g-dev libncurses5-dev libssl-dev libgdbm-dev libffi-dev unzip

RUN git clone https://github.com/pyenv/pyenv.git ~/.pyenv
RUN echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.bashrc
RUN echo 'export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.bashrc
RUN echo 'eval "$(pyenv init -)"' >> ~/.bashrc

RUN bash -c "source ~/.bashrc && pyenv install 3.5.6"
RUN bash -c "source ~/.bashrc && pyenv install 3.6.8"
RUN bash -c "source ~/.bashrc && pyenv install 3.7.2"

RUN bash -c "source ~/.bashrc && pyenv global 3.7.2"

ADD ./requirements_dev.txt /opt/pyterranetes/

RUN bash -c "source ~/.bashrc && pyenv shell 3.5.6 && pip install --upgrade pip && pip install -r /opt/pyterranetes/requirements_dev.txt"
RUN bash -c "source ~/.bashrc && pyenv shell 3.6.8 && pip install --upgrade pip && pip install -r /opt/pyterranetes/requirements_dev.txt"
RUN bash -c "source ~/.bashrc && pyenv shell 3.7.2 && pip install --upgrade pip && pip install -r /opt/pyterranetes/requirements_dev.txt"
    
RUN curl -O https://releases.hashicorp.com/terraform/0.11.11/terraform_0.11.11_linux_amd64.zip
RUN unzip terraform_0.11.11_linux_amd64.zip
RUN mv ./terraform /usr/bin/
RUN rm terraform_0.11.11_linux_amd64.zip



